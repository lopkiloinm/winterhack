import argparse
import asyncio
import json
import os
import secrets
from pathlib import Path

from aiohttp import web
from uagents import Agent, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

from signals import brief, collect, rank, topic

PROFILES = {
    "Scout": "Find recent company headlines with dates and links from Google News and Hacker News.",
    "Filter": "Cluster repeated headlines and explain the priority score for each event.",
    "Editor": "Delegate a competitor scan and turn five linked findings into up to three team actions.",
}


class Task(Model):
    query: str
    rows: list[dict] | None = None


class Result(Model):
    data: dict


def seeds():
    path = Path(".seeds")
    if not path.exists():
        with os.fdopen(
            os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as file:
            json.dump({role: secrets.token_hex(32) for role in PROFILES}, file)
    return json.loads(path.read_text())


async def ask(ctx, agent, task):
    reply, status = await ctx.send_and_receive(agent.address, task, Result, timeout=18)
    if not reply:
        raise RuntimeError(status.detail)
    return reply.data


async def report(ctx, agents, query, extras=()):
    data = await ask(ctx, agents["Scout"], Task(query=query))
    rows = data["rows"] + list(extras)
    groups = (await ask(ctx, agents["Filter"], Task(query=query, rows=rows)))["groups"]
    text = brief(query, groups) + "\n\nFeeds: " + json.dumps(data["feeds"])
    return {
        "query": query,
        "feeds": data["feeds"],
        "total": len(rows),
        "groups": groups,
        "text": text,
    }


def install_chat(role, agents, publish):
    protocol = Protocol(spec=chat_protocol_spec)

    @protocol.on_message(ChatAcknowledgement)
    async def ack(ctx, sender, msg):
        pass

    @protocol.on_message(ChatMessage)
    async def chat(ctx, sender, msg):
        await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
        if any(isinstance(c, EndSessionContent) for c in msg.content):
            return
        try:
            raw = msg.text().strip()
            machine = raw[:5].lower() == "json "
            query = topic(raw[5:] if machine else raw)
            if role == "Editor":
                data = await report(ctx, agents, query)
                rows = data["groups"]
                text = data["text"]
            else:
                data = await collect(query)
                rows = data["rows"] if role == "Scout" else rank(data["rows"])
                text = f"{query} · 7 days · {len(rows)} results · {data['feeds']}\n"
                for row in rows[:5]:
                    if role == "Filter":
                        text += f"\n{row['category']} · {row['reason']}\n"
                    text += f"\n{row['title']} — {row['source']}\n{row['url']}\n"
            if machine:
                fields = ["title", "source", "stamp", "url"]
                if role != "Scout":
                    fields += ["score", "category", "reason"]
                if role == "Editor":
                    fields += ["owner", "action"]
                text = json.dumps(
                    {
                        "version": 1,
                        "agent": role,
                        "query": query,
                        "feeds": data["feeds"],
                        "results": [{k: r[k] for k in fields} for r in rows[:5]],
                    },
                    ensure_ascii=False,
                )
        except ValueError as error:
            text = (
                json.dumps({"version": 1, "error": str(error)})
                if machine
                else str(error)
            )
        except Exception:
            ctx.logger.exception("Scan failed")
            text = (
                json.dumps({"version": 1, "error": "Scan unavailable"})
                if machine
                else "Scan unavailable. Please retry."
            )
        await ctx.send(
            sender, ChatMessage(content=[TextContent(text), EndSessionContent()])
        )

    agents[role].include(protocol, publish_manifest=publish)


def build(public=False):
    keys = seeds()
    agents = {}
    for i, (role, description) in enumerate(PROFILES.items()):
        agent = Agent(
            name="Rival Watcher " + role,
            seed=keys[role],
            description=description,
            port=8111 + i,
            host="127.0.0.1",
            mailbox=public,
            report_events=public,
            enable_agent_inspector=public,
            mark_inactive_on_shutdown=public,
        )
        agents[role] = agent
        print(role, agent.address, flush=True)

    @agents["Scout"].on_message(Task, replies={Result})
    async def scan(ctx, sender, msg):
        if sender == agents["Editor"].address:
            await ctx.send(sender, Result(data=await collect(topic(msg.query))))

    @agents["Filter"].on_message(Task, replies={Result})
    async def filter_rows(ctx, sender, msg):
        if sender == agents["Editor"].address:
            await ctx.send(sender, Result(data={"groups": rank(msg.rows or [])}))

    for role in agents:
        install_chat(role, agents, public)
    return agents


def market_inputs(query):
    from signals import item

    path = Path("purchases.json")
    rows, credits = [], []
    for entry in json.loads(path.read_text()) if path.exists() else []:
        if entry["company"].casefold() != query.casefold():
            continue
        label = entry["creation"] + " by " + entry["creator"]
        row = item(entry["headline"], label, entry["url"], entry["timestamp"])
        import time

        if not row or not 0 <= time.time() - row["stamp"] <= 604800:
            raise ValueError("Check purchased source URL and timestamp.")
        rows.append(row)
        credits.append(label)
    return rows, list(dict.fromkeys(credits))


async def main(public):
    agents = build(public)
    if public:
        await asyncio.gather(*(a.run_async() for a in agents.values()))
        return
    for agent in agents.values():
        agent.include(agent._protocol)
        agent.start_message_receivers()

    async def run(request):
        try:
            query = topic(request.query.get("q", ""))
            extras, credits = market_inputs(query)
            result = await report(
                agents["Editor"]._build_context(), agents, query, extras
            )
            result["addresses"] = {k: a.address for k, a in agents.items()}
            if credits:
                result["text"] += "\n\nMarketplace inputs: " + "; ".join(credits)
            return web.json_response(result)
        except (ValueError, KeyError, TypeError) as error:
            raise web.HTTPBadRequest(text=str(error))
        except RuntimeError:
            raise web.HTTPServiceUnavailable(text="Agent unavailable. Retry the scan.")

    async def home(request):
        return web.FileResponse("index.html")

    app = web.Application()
    app.router.add_get("/", home)
    app.router.add_get("/scan", run)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 8060).start()
    print("http://127.0.0.1:8060", flush=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mailbox",
        action="store_true",
        help="Start public Agentverse mailbox agents instead of the local dashboard",
    )
    try:
        asyncio.run(main(parser.parse_args().mailbox))
    except KeyboardInterrupt:
        pass
