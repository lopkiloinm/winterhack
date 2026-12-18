import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer
from uagents import Agent
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
)

import northstar as ns


class Inputs(unittest.TestCase):
    def test_theme(self):
        data = ns.validate(ns.DEMO)
        self.assertEqual(ns.research(data)["angle"], "Shared experience")
        self.assertEqual(ns.research({**data, "reviews": []})["angle"], "Product first")

    def test_credits(self):
        rows = [
            {"kind": k, "creator": "Test fixture " + k, "creation": k, "value": v}
            for k, v in [
                ("review", "a great gift"),
                ("cta", "Visit today"),
                ("tagline", "Test caption"),
            ]
        ]
        result = ns.research(
            ns.validate({**ns.DEMO, "reviews": [], "contributions": rows})
        )
        self.assertEqual(
            (result["tagline"], result["cta"], result["angle"]),
            ("Test caption", "Visit today", "Gift giving"),
        )

    def test_bad_input(self):
        for override in [
            {"brand": ""},
            {"reference": "../../notes"},
            {"reviews": None},
            {"goal": "a" * 65},
            {"contributions": [{}]},
        ]:
            with self.assertRaises(ValueError):
                ns.validate({**ns.DEMO, **override})


class Production(unittest.IsolatedAsyncioTestCase):
    async def test_full_workshop(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(ns, "STORE", Path(tmp)):
            studio = ns.Studio()
            studio.start()
            buyer = Agent(seed="northstar isolated chat buyer", report_events=False)

            @buyer.on_message(ChatAcknowledgement)
            async def ack(ctx, sender, msg):
                pass

            buyer.include(buyer._protocol)
            buyer.start_message_receivers()
            for name, agent in studio.agents.items():
                answer, status = await buyer._build_context().send_and_receive(
                    agent.address,
                    ChatMessage(content=[TextContent("demo")]),
                    ChatMessage,
                    timeout=30,
                )
                self.assertIsNotNone(answer, status.detail)
                self.assertEqual(json.loads(answer.text())["agent"], name)
            async with TestClient(TestServer(studio.http())) as client:
                response = await client.post(
                    "/api/jobs", headers={"Host": "localhost:8064"}, json=ns.DEMO
                )
                self.assertEqual(response.status, 202)
                job = await response.json()
                await asyncio.wait_for(asyncio.gather(*studio.running), timeout=180)
                result = await (await client.get(job["trace"])).json()
                self.assertEqual(result["status"], "ready", result)
                self.assertEqual(
                    [e["agent"] for e in result["events"]],
                    list(ns.ROLES) + ["Aurora", "Krampus", "Claus"],
                )
                checks = [
                    e["data"]["approved"]
                    for e in result["events"]
                    if e["agent"] == "Krampus"
                ]
                self.assertEqual(checks, [False, True])
                for url in [result["video"], result["stage"]]:
                    self.assertEqual((await client.head(url)).status, 200)
