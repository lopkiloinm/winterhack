"""Northstar: six Fetch agents and a loopback-only production desk."""

import argparse
import asyncio
import base64
import binascii
import io
import json
import logging
import os
import re
import secrets
import time
from pathlib import Path

from aiohttp import web
from PIL import Image, ImageOps
from uagents import Agent, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "film/out/factory"
STORE = ROOT / ".northstar"
ROLES = {
    "Claus": "Producer",
    "Polaris": "Market intelligence",
    "Prism": "Video analysis",
    "Frost": "3D stage design",
    "Aurora": "Film production",
    "Krampus": "Quality control",
}
DEMO = {
    "brand": "Holly’s Bakery",
    "product": "Gingerbread house kits",
    "goal": "Sell Christmas kits",
    "reviews": ["We loved decorating ours together.", "A new family tradition."],
    "reference": "Holly",
}
RULES = [
    (
        "Shared experience",
        r"family|families|together|kids|children|tradition|decorate|decorating",
        "Make a memory together.",
    ),
    ("Gift giving", r"gift|present|surprise|wrap", "For someone on your list."),
    (
        "Convenience",
        r"fast|easy|quick|simple|delivery|convenient",
        "More time for Christmas.",
    ),
    (
        "Craft",
        r"quality|handmade|crafted|detail|fresh",
        "Made with care this Christmas.",
    ),
    ("Value", r"affordable|budget|price|value", "A little goes a long way."),
]


def text(value, limit):
    if (
        not isinstance(value, str)
        or not value.strip()
        or not value.isprintable()
        or len(value) > limit
    ):
        raise ValueError(f"Expected 1–{limit} printable characters")
    return value.strip()


def validate(obj):
    if not isinstance(obj, dict):
        raise ValueError("Send a JSON object")
    data = {
        k: text(obj.get(k), limit)
        for k, limit in [("brand", 32), ("product", 45), ("goal", 64)]
    }
    ref = obj.get("reference") or "Holly"
    if ref not in ("Holly", "Workshop"):
        raise ValueError("Unknown reference film")
    data["reference"] = ref
    reviews = obj.get("reviews", [])
    entries = obj.get("contributions", [])
    if (
        not isinstance(reviews, list)
        or len(reviews) > 8
        or not isinstance(entries, list)
        or len(entries) > 10
    ):
        raise ValueError("Maximum 8 reviews and 10 contributions")
    data["reviews"] = [text(r, 180) for r in reviews]
    data["contributions"] = []
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") not in (
            "review",
            "tagline",
            "cta",
        ):
            raise ValueError("Contribution must be a review, tagline or cta")
        kind = entry["kind"]
        if kind != "review" and any(c["kind"] == kind for c in data["contributions"]):
            raise ValueError("Supply at most one tagline and one CTA")
        data["contributions"].append(
            {
                "kind": kind,
                "creator": text(entry.get("creator"), 64),
                "creation": text(entry.get("creation"), 80),
                "value": text(
                    entry.get("value"), {"review": 180, "tagline": 48, "cta": 32}[kind]
                ),
            }
        )
    data["template"] = not obj.get("photo")
    return data


def save_photo(value, folder):
    if not isinstance(value, str) or not re.match(
        "^data:image/(jpeg|png);base64,", value
    ):
        raise ValueError("Use JPEG or PNG")
    try:
        raw = base64.b64decode(value.partition(",")[2], validate=True)
        if len(raw) > 4194304:
            raise ValueError("Photo exceeds 4 MB")
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as image:
            if image.width * image.height > 20000000:
                raise ValueError("Max 20 megapixels")
            image.thumbnail((1920, 1920))
            ImageOps.exif_transpose(image).convert("RGB").save(folder / "input.png")
    except (OSError, Image.DecompressionBombError, binascii.Error) as exc:
        raise ValueError("Invalid photo") from exc


def research(data):
    lines = list(data["reviews"])
    custom = {}
    for item in data["contributions"]:
        if item["kind"] == "review":
            lines.append(item["value"])
        else:
            custom[item["kind"]] = item["value"]
    scores = [
        (
            [
                i + 1
                for i, r in enumerate(lines)
                if re.search(pattern, r, re.IGNORECASE)
            ],
            theme,
            copy,
        )
        for theme, pattern, copy in RULES
    ]
    matches, angle, copy = max(scores, key=lambda s: len(s[0]))
    if not matches:
        angle, copy = "Product first", data["product"]
    if "gingerbread" in data["product"].lower() and angle == "Shared experience":
        copy = "Build it together."
    goal = data["goal"].lower()
    cta = (
        "Book now"
        if "book" in goal
        else "Visit us"
        if "visit" in goal
        else "Order today"
        if re.search("shop|sell|order|buy", goal)
        else "Discover more"
    )
    return {
        "method": "Theme counts in supplied reviews",
        "angle": angle,
        "evidence": [lines[i - 1] for i in matches],
        "review_count": len(lines),
        "tagline": custom.get("tagline", copy),
        "cta": custom.get("cta", cta),
    }


class Order(Model):
    job: str
    revision: bool = False
    data: dict


class Result(Model):
    data: dict


def keys():
    STORE.mkdir(mode=0o700, exist_ok=True)
    f = STORE / "identities.json"
    if not f.exists():
        with os.fdopen(
            os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
        ) as fp:
            json.dump({name: secrets.token_hex(32) for name in ROLES}, fp)
    return json.loads(f.read_text())


def execute(role, folder, d, revision):
    if role == "Polaris":
        return research(d)
    if role == "Prism":
        from renderer import analyze

        result = analyze(ASSETS / (d["reference"] + ".mp4"))
        return {
            "reference": d["reference"],
            "analysis": result,
            "opening_seconds": float(result["recommended_cut"]),
            "storyboard": [d["angle"], d["product"], d["cta"]],
        }
    if role == "Frost":
        from frost import build_stage

        return build_stage(folder, d)
    if role == "Aurora":
        import shutil

        from renderer import render

        output = render(folder, d, revision=revision)
        name = "revised.mp4" if revision else "draft.mp4"
        if output.resolve() != (folder / name).resolve():
            shutil.copyfile(output, folder / name)
        return {
            "file": name,
            "revision": revision,
            "opening_seconds": d["opening_seconds"],
            "tagline": d["tagline"],
            "cta": d["cta"],
        }
    if role == "Krampus":
        from renderer import inspect_ad

        return inspect_ad(folder / d["file"], folder)
    raise ValueError("Unknown agent")


class Studio:
    def __init__(self, public=False):
        self.jobs = {}
        self.running = set()
        self.lock = asyncio.Lock()
        self.public = public
        seeds = keys()
        self.agents = {
            name: Agent(
                name="Northstar " + name,
                seed=seeds[name],
                port=8150 + i,
                readme_path=str(ROOT / "agents" / name / "README.md"),
                host="127.0.0.1",
                description=f"{role}. Send demo for a sample or a JSON campaign brief.",
                mailbox=public,
                enable_agent_inspector=public,
                report_events=public,
                mark_inactive_on_shutdown=public,
            )
            for i, (name, role) in enumerate(ROLES.items())
        }
        for role, agent in self.agents.items():
            self.install(role, agent)

    def start(self):
        for agent in self.agents.values():
            agent.include(agent._protocol)
            agent.start_message_receivers()

    def directory(self):
        return {
            "public": self.public,
            "agents": [
                {"name": n, "role": ROLES[n], "address": a.address}
                for n, a in self.agents.items()
            ],
        }

    def install(self, role, agent):
        if role != "Claus":

            @agent.on_message(Order, replies={Result})
            async def handle(ctx, sender, msg):
                if sender != self.agents["Claus"].address or msg.job not in self.jobs:
                    return
                try:
                    result = await asyncio.to_thread(
                        execute, role, STORE / msg.job, msg.data, msg.revision
                    )
                    json.dumps(result, allow_nan=False)
                except Exception:
                    logging.exception("Agent %s failed", role)
                    result = {"error": f"{role} could not complete the order"}
                await ctx.send(sender, Result(data=result))

        chat = Protocol(spec=chat_protocol_spec)

        @chat.on_message(ChatAcknowledgement)
        async def ack(ctx, sender, msg):
            pass

        @chat.on_message(ChatMessage)
        async def respond(ctx, sender, msg):
            await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
            if any(isinstance(c, EndSessionContent) for c in msg.content):
                return
            try:
                raw = msg.text().strip()
                obj = DEMO if raw.lower() == "demo" else json.loads(raw)
                data = validate(obj)
                insight = research(data)
                if role == "Polaris":
                    answer = insight
                elif role == "Prism":
                    answer = await asyncio.to_thread(
                        execute, role, None, {**data, **insight}, False
                    )
                elif role == "Claus":
                    answer = {
                        "plan": list(ROLES),
                        "brief": data,
                        "output": "15s MP4",
                        "creative": insight,
                    }
                elif role == "Frost":
                    answer = {
                        "stage": "Winter product card",
                        "texture": data["product"],
                        "format": "GLB",
                        "headline": insight["tagline"],
                    }
                elif role == "Aurora":
                    answer = {
                        "edit": [
                            data["product"],
                            insight["tagline"],
                            data["brand"],
                            insight["cta"],
                        ],
                        "seconds": 15,
                    }
                else:
                    from renderer import analyze

                    metrics = await asyncio.to_thread(
                        analyze, ASSETS / (data["reference"] + ".mp4")
                    )
                    answer = {
                        "reference": data["reference"],
                        "metrics": metrics,
                        "duration_ok": abs(metrics["duration"] - 15) < 0.25,
                    }
                answer = {"agent": role, "mode": "preview", "result": answer}
            except (TypeError, ValueError, AttributeError):
                answer = {
                    "example": DEMO,
                    "hint": "Send demo or JSON. Full rendering requires the local studio.",
                }
            except Exception:
                logging.exception("Preview failed")
                answer = {"error": "Preview unavailable"}
            await ctx.send(
                sender,
                ChatMessage(
                    content=[TextContent(json.dumps(answer)), EndSessionContent()]
                ),
            )

        agent.include(chat, publish_manifest=self.public)

    def submit(self, obj):
        data = validate(obj)
        if len(self.running) >= 3 or len(self.jobs) >= 40:
            raise ValueError("Studio queue full")
        key = secrets.token_hex(16)
        folder = STORE / key
        folder.mkdir(mode=0o700)
        try:
            if obj.get("photo"):
                save_photo(obj["photo"], folder)
        except Exception:
            import shutil

            shutil.rmtree(folder)
            raise
        job = self.jobs[key] = {
            "id": key,
            "status": "queued",
            "events": [],
            "credits": data["contributions"],
            "trace": f"/api/jobs/{key}",
        }
        task = asyncio.create_task(self.produce(job, data))
        self.running.add(task)
        task.add_done_callback(self.running.discard)
        return job

    async def produce(self, job, data):
        key = job["id"]
        folder = STORE / key
        ctx = self.agents["Claus"]._build_context()

        def record(role, stage, payload):
            job["events"].append(
                {
                    "agent": role,
                    "address": self.agents[role].address,
                    "stage": stage,
                    "data": payload,
                    "at": round(time.time(), 3),
                }
            )
            temp = folder / "receipt.tmp"
            temp.write_text(json.dumps(job, ensure_ascii=False, indent=2))
            temp.replace(folder / "receipt.json")

        async def call(role, revision=False):
            job["active"] = role
            result, status = await ctx.send_and_receive(
                self.agents[role].address,
                Order(job=key, data=data, revision=revision),
                Result,
                timeout=150,
            )
            if result is None:
                raise RuntimeError(role + " timed out: " + status.detail)
            payload = result.data
            if payload.get("error"):
                raise RuntimeError(payload["error"])
            if role == "Frost":
                payload.update(
                    stage_url=f"/files/{key}/stage.glb",
                    image_url=f"/files/{key}/product.png",
                )
            if role == "Aurora":
                payload["url"] = f"/files/{key}/" + payload["file"]
            record(role, "Revision" if revision else ROLES[role], payload)
            return payload

        async with self.lock:
            try:
                job.update(status="running", active="Claus")
                record(
                    "Claus",
                    "Production plan",
                    {
                        "brand": data["brand"],
                        "product": data["product"],
                        "goal": data["goal"],
                        "route": list(ROLES)[1:],
                        "seconds": 15,
                        "source": "Bakery template"
                        if data["template"]
                        else "Uploaded photo",
                        "new_api_spend_usd": 0,
                    },
                )
                data.update(await call("Polaris"))
                data.update(await call("Prism"))
                await call("Frost")
                for revision in (False, True):
                    data.update(await call("Aurora", revision))
                    report = await call("Krampus", revision)
                    if report["approved"]:
                        break
                    data["corrections"] = report["issues"]
                else:
                    raise RuntimeError(
                        "Final quality check failed. See the inspection report."
                    )
                job.update(
                    status="ready",
                    active=None,
                    video=data["url"],
                    stage=f"/files/{key}/stage.glb",
                )
                record(
                    "Claus",
                    "Delivered",
                    {"video": job["video"], "credits": job["credits"]},
                )
            except Exception as exc:
                logging.exception("Production failed")
                job.update(status="failed", error=str(exc))
                record("Claus", "Stopped", {"reason": str(exc)})

    def http(self):
        app = web.Application(client_max_size=6 * 1024 * 1024)

        async def home(request):
            return web.FileResponse(ROOT / "studio.html")

        async def directory(request):
            return web.json_response(self.directory())

        async def submit(request):
            if (
                request.content_type != "application/json"
                or request.host not in ("127.0.0.1:8064", "localhost:8064")
                or request.headers.get("Origin", "http://" + request.host)
                != "http://" + request.host
            ):
                raise web.HTTPForbidden()
            try:
                return web.json_response(self.submit(await request.json()), status=202)
            except ValueError as exc:
                return web.json_response({"error": str(exc)}, status=400)

        async def lookup(request):
            key = request.match_info["key"]
            job = self.jobs.get(key)
            if job:
                return web.json_response(job, headers={"Cache-Control": "no-store"})
            if (STORE / key / "receipt.json").is_file():
                return web.FileResponse(STORE / key / "receipt.json")
            raise web.HTTPNotFound()

        async def output(request):
            name = request.match_info["name"]
            path = STORE / request.match_info["key"] / name
            if (
                name not in ("stage.glb", "product.png", "draft.mp4", "revised.mp4")
                or not path.is_file()
            ):
                raise web.HTTPNotFound()
            return web.FileResponse(path)

        app.router.add_get("/", home)
        app.router.add_get("/api/agents", directory)
        app.router.add_post("/api/jobs", submit)
        app.router.add_get("/api/jobs/{key:[a-f0-9]{32}}", lookup)
        app.router.add_get("/files/{key:[a-f0-9]{32}}/{name}", output)
        app.router.add_static("/assets/", ASSETS)
        return app


async def main(args):
    studio = Studio(args.mailbox)
    print(json.dumps(studio.directory(), indent=2), flush=True)
    if args.list:
        return
    if not args.mailbox:
        studio.start()
    runner = web.AppRunner(studio.http())
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 8064).start()
    try:
        if args.mailbox:
            await asyncio.gather(*(a.run_async() for a in studio.agents.values()))
        else:
            await asyncio.Event().wait()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mailbox", action="store_true")
    parser.add_argument("--list", action="store_true")
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
