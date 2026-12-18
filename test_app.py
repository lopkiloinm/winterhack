import time
import unittest
from unittest.mock import patch

from uagents import Agent

from app import ChatAcknowledgement, ChatMessage, TextContent, build
from signals import brief, item, rank, topic


def sample():
    return item(
        "Acme launches a new mobile app",
        "News",
        "https://example.org/a",
        time.time() - 30,
    )


class Tests(unittest.TestCase):
    def test_rank(self):
        r = sample()
        groups = rank([r, dict(r, source="Wire", url="https://example.org/b"), r])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["score"], 80)
        self.assertIn("Product:", brief("Acme", groups))
        self.assertIn("No matching", brief("Acme", []))

    def test_topic(self):
        self.assertEqual(topic("Watch Acme for me"), "Acme")
        with self.assertRaises(ValueError):
            topic("https://example.com")


class ChatTest(unittest.IsolatedAsyncioTestCase):
    async def test_three_agents(self):
        agents = build()
        buyer = Agent(seed="local only test client", report_events=False)

        @buyer.on_message(ChatAcknowledgement)
        async def ack(ctx, sender, msg):
            pass

        for a in [buyer, *agents.values()]:
            a.include(a._protocol)
            a.start_message_receivers()
        with patch(
            "app.collect", return_value={"rows": [sample()], "feeds": {"News": 1}}
        ):
            for agent in agents.values():
                reply, status = await buyer._build_context().send_and_receive(
                    agent.address,
                    ChatMessage(content=[TextContent("Acme")]),
                    ChatMessage,
                    timeout=3,
                )
                self.assertIsNotNone(reply, status.detail)
                self.assertIn("Acme launches", reply.text())
                import json

                reply, _ = await buyer._build_context().send_and_receive(
                    agent.address,
                    ChatMessage(content=[TextContent("JSON Acme")]),
                    ChatMessage,
                    timeout=3,
                )
                payload = json.loads(reply.text())
                self.assertEqual(payload["results"][0]["url"], sample()["url"])
                if payload["agent"] == "Editor":
                    self.assertEqual(payload["results"][0]["owner"], "Product")
