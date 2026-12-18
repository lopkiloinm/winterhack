"""Run the public, read-only chat interfaces to the local VECTOR desk."""

import asyncio
import json
import secrets
import time
from pathlib import Path
import httpx
from uagents import Agent, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

ROOT = Path(__file__).resolve().parent
ROLES = {
    "Pulse": "BTC market intelligence: compare 24h historical direction with a Jev-weighted forecast and source counts.",
    "Cover": "BTC downside pricing: compare 24h loss thresholds and hypothetical premiums for a fixed $1,000 payout.",
    "Depth": "Prediction market liquidity: compare paired Kalshi and Polymarket quotes, LMSR allocations and simulated LP exposure.",
}


def answer(role, s):
    if s.get("error") or not 0 <= time.time() - s.get("at", 0) <= 330:
        return (
            "Fresh market data unavailable. Try again after the next five-minute cycle."
        )
    f = s["forecast"]
    lines = [
        f"Odd Jobs / {role} · BTC at ${s['prices'][-1]:,.2f} · {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(s['at']))}"
    ]
    if role == "Pulse":
        lines += [
            f"24h P(up) {f['probability']:.1%} vs historical {f['base']:.1%}. Mean scenario return {f['mean']:+.2%}.",
            "Inputs: " + ", ".join(f"{k}: {len(v)}" for k, v in s["evidence"].items()),
            "Jev 1.16 signal weighting"
            if s["scores"]
            else "Historical fallback: Jev unavailable",
        ]
    elif role == "Cover":
        lines += (
            ["24h close decline | estimated risk | paper premium per $1,000 payout"]
            + [
                f"{r['drop']:.0%} | {r['p']:.1%} | ${r['premium']:.2f}"
                for r in s["insurance"]
            ]
            + [
                "15% loading + $2. Sparse, overlapping historical observations; not insurance for sale."
            ]
        )
    else:
        rows = [p for p in s["pools"] if not p["paused"] and p["expiry"] > time.time()]
        lines += (
            ["BTC above | Kalshi bid/ask | Poly bid/ask | LMSR YES | loss budget"]
            if rows
            else ["No qualifying pairs. Maker paused."]
        )
        for p in rows[:6]:
            quotes = " | ".join(f"{b:.2f}/{a:.2f}" for b, a in p["quotes"])
            lines.append(
                f"${p['strike']:,} {time.strftime('%d %b %H:%M UTC', time.gmtime(p['expiry']))} | {quotes} | {p['price']:.1%} | ${p['budget']:.2f}"
            )
        lines.append("Different settlement sources. Not executable arbitrage.")
    return "\n".join(
        lines
        + [
            "Research only. No orders. Replay: https://northstar-workshop-2026.vercel.app/vector.html"
        ]
    )


def build(role, port):
    key = ROOT / ".northstar" / f"{role}.private"
    key.parent.mkdir(exist_ok=True)
    if not key.exists():
        with key.open("x") as fp:
            key.chmod(0o600)
            fp.write(secrets.token_hex(32))
    guide = ROOT / "agents" / role / "README.md"
    agent = Agent(
        name="Odd Jobs " + role,
        seed=key.read_text().strip(),
        port=port,
        host="127.0.0.1",
        mailbox=True,
        enable_agent_inspector=True,
        report_events=True,
        mark_inactive_on_shutdown=True,
        description=ROLES[role] + " Send demo.",
        readme_path=str(guide),
    )
    chat = Protocol(spec=chat_protocol_spec)

    @chat.on_message(ChatAcknowledgement)
    async def ack(ctx, sender, msg):
        pass

    @chat.on_message(ChatMessage)
    async def respond(ctx, sender, msg):
        await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
        if any(isinstance(x, EndSessionContent) for x in msg.content):
            return
        try:
            async with httpx.AsyncClient(timeout=4, trust_env=False) as client:
                s = (
                    (await client.get("http://127.0.0.1:8077/state"))
                    .raise_for_status()
                    .json()
                )
            route = (
                "Depth"
                if role == "Pulse" and msg.text().strip().lower() == "depth"
                else role
            )
            text = answer(route, s)
            if route == "Pulse":
                text += "\nSend depth for the paired market liquidity report."
        except Exception:
            text = "The local market desk is unavailable. Historical replay: https://northstar-workshop-2026.vercel.app/vector.html"
        await ctx.send(
            sender, ChatMessage(content=[TextContent(text), EndSessionContent()])
        )

    agent.include(chat, publish_manifest=True)
    return agent


async def main():
    agents = [build(role, 8160 + i) for i, role in enumerate(ROLES)]
    print(json.dumps(dict(zip(ROLES, [a.address for a in agents]))), flush=True)
    await asyncio.gather(*(a.run_async() for a in agents))


if __name__ == "__main__":
    asyncio.run(main())
