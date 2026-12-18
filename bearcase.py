"""VECTOR → BearCase. Print the prompt by default; --live sends exactly once."""

import argparse
import asyncio
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from time import time
from uuid import uuid4

from uagents.communication import Envelope, send_exchange_envelope
from uagents.resolver import GlobalResolver
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)
from uagents_core.identity import Identity

BEARCASE = "agent1qwzak9pq3dt9xqds3stkhxf0rjh7758jt9yrx95wr6lfgvezrnyf2vxel6f"
OUTPUT = Path(__file__).resolve().parent / ".northstar" / "bearcase.json"


def prompt(day):
    return (
        f"VECTOR to BearCase: Will BTC be strictly above $46,000 on {day} at "
        "20:00 UTC, using Binance spot BTCUSDT as the reference? Give the strongest "
        "counterargument to YES, the key downside catalyst and what would invalidate "
        "your bear case. Use public information only, flag missing data and do not "
        "invent prices. Reply in plain text. Analysis only; no trades."
    )


def parse_reply(request, reply):
    if not isinstance(reply, Envelope):
        raise ValueError(reply.detail)
    if (
        reply.sender != BEARCASE
        or reply.target != request.sender
        or reply.session != request.session
        or not reply.signature
        or not reply.verify()
    ):
        raise ValueError("Unverified or unrelated reply")
    if reply.schema_digest == ChatAcknowledgement.build_schema_digest(
        ChatAcknowledgement
    ):
        raise ValueError("Acknowledgement only; no counterargument received")
    if reply.schema_digest != request.schema_digest:
        raise ValueError("Not a ChatMessage")
    message = ChatMessage.model_validate_json(reply.decode_payload())
    return "\n".join(
        c.text for c in message.content if isinstance(c, TextContent)
    ).strip()


async def live(question):
    address, endpoints = await GlobalResolver().resolve(BEARCASE)
    # Prefer the agent's direct submit endpoint over asynchronous mailbox delivery.
    direct = [
        url
        for url in endpoints or []
        if url.startswith("https://") and "/mailbox/" not in url
    ]
    if address != BEARCASE or not direct:
        raise ValueError("No direct HTTPS endpoint resolved")
    identity = Identity.generate()
    message = ChatMessage(content=[TextContent(type="text", text=question)])
    request = Envelope(
        version=1,
        sender=identity.address,
        target=BEARCASE,
        session=uuid4(),
        schema_digest=message.build_schema_digest(message),
        protocol_digest=chat_protocol_spec.digest,
        expires=int(time()) + 45,
    )
    request.encode_payload(message.model_dump_json())
    request.sign(identity)
    reply = await send_exchange_envelope(request, direct[:1], sync=True, timeout=45)
    return parse_reply(request, reply), {
        "source": "chat_protocol",
        "session": str(request.session),
    }


def save(question, response, metadata, path=OUTPUT):
    if not response.strip():
        raise ValueError("No response text")
    record = {
        "agent": BEARCASE,
        "prompt": question,
        "response": response.strip(),
        "saved_at": datetime.now(UTC).isoformat(),
        **metadata,
    }
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument(
        "--import-response",
        action="store_true",
        help="Read pasted BearCase text from stdin until EOF",
    )
    parser.add_argument(
        "--day", type=date.fromisoformat, help="UTC resolution date for manual use"
    )
    args = parser.parse_args()
    tomorrow = datetime.now(UTC).date() + timedelta(days=1)
    if args.live and args.day:
        parser.error("--live uses tomorrow UTC")
    day = args.day or tomorrow
    question = prompt(day)
    print(question, flush=True)
    if not args.live and not args.import_response:
        return
    try:
        if args.live:
            response, metadata = asyncio.run(live(question))
        else:
            response, metadata = sys.stdin.read(), {"source": "manual_unverified"}
        save(question, response, metadata)
    except (ValueError, OSError, RuntimeError) as error:
        sys.exit(
            f"{error}. Paste the prompt into BearCase, then run: "
            f".venv/bin/python bearcase.py --import-response --day {day} < reply.txt"
        )
    print(OUTPUT)


if __name__ == "__main__":
    main()
