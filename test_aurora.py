import json
import unittest
from unittest.mock import patch

from uagents import Agent
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, TextContent
from aurora import EXAMPLE, Producer, brief, build


class FilmTest(unittest.IsolatedAsyncioTestCase):
    def test_limits(self):
        for change in [{'theme':'../other'}, {'message':'x'*41}, {'title':' '}, {'narrated':True}]:
            with self.assertRaises(ValueError):
                brief({**EXAMPLE, **change})

    async def test_buyer(self):
        producer = Producer()
        agent = build(producer)
        buyer = Agent(seed='test film client', report_events=False)

        @buyer.on_message(ChatAcknowledgement)
        async def ack(ctx, sender, msg):
            pass

        for member in (buyer, agent):
            member.include(member._protocol)
            member.start_message_receivers()
        with patch.object(producer, 'render') as render:
            reply, status = await buyer._build_context().send_and_receive(
                agent.address, ChatMessage(content=[TextContent(json.dumps(EXAMPLE))]),
                ChatMessage, timeout=5,
            )
            self.assertIsNotNone(reply, status.detail)
            response = json.loads(reply.text())
            self.assertEqual(response['status'], 'queued')
            render.assert_awaited_once_with(response['poll'].split('/')[-1], EXAMPLE)
