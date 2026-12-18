"""Local Northstar film agent. Run with .venv/bin/python aurora.py."""
import asyncio
import json
import os
import secrets
from pathlib import Path

from aiohttp import web
from uagents import Agent, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec,
)

ROOT = Path(__file__).resolve().parent
FILM = ROOT / 'film'
THEMES = tuple(json.loads((FILM / 'spots.json').read_text()))
BASE = 'http://127.0.0.1:8061'
EXAMPLE = {'theme': 'Aurora', 'title': 'Night Owl', 'message': 'Hot cocoa until midnight.'}


def brief(data):
    if not isinstance(data, dict) or set(data) != set(EXAMPLE):
        raise ValueError('Send theme, title and message only.')
    if data['theme'] not in THEMES:
        raise ValueError('Choose one of: ' + ', '.join(THEMES))
    for key, limit in [('title', 16), ('message', 40)]:
        value = data[key]
        if not isinstance(value, str) or not value.isprintable() or not 1 <= len(value.strip()) <= limit:
            raise ValueError(f'{key}: use 1–{limit} printable characters.')
    return {key: value.strip() for key, value in data.items()}


class Producer:
    def __init__(self):
        self.jobs = {}
        self.lock = asyncio.Lock()

    def submit(self, data):
        props = brief(data)
        if len(self.jobs) >= 30:
            raise ValueError('Session render limit reached.')
        if sum(j['status'] in ('queued', 'rendering') for j in self.jobs.values()) >= 3:
            raise ValueError('Queue full. Try again shortly.')
        ticket = secrets.token_hex(16)
        job = self.jobs[ticket] = {'status':'queued', 'poll':f'{BASE}/jobs/{ticket}'}
        asyncio.create_task(self.render(ticket, props))
        return job.copy()

    async def render(self, ticket, props):
        job = self.jobs[ticket]
        async with self.lock:
            job['status'] = 'rendering'
            output = FILM / 'out' / f'{ticket}.mp4'
            try:
                process = await asyncio.create_subprocess_exec(
                    FILM / 'node_modules/.bin/remotion', 'render', props['theme'], output,
                    '--props=' + json.dumps({**props, 'narrated':False}), '--concurrency=4',
                    cwd=FILM, stdout=asyncio.subprocess.DEVNULL,
                )
                try:
                    code = await asyncio.wait_for(process.wait(), 240)
                except (TimeoutError, asyncio.CancelledError):
                    process.kill()
                    await process.wait()
                    raise
                if code or not output.stat().st_size:
                    raise RuntimeError('Render failed')
                job.update(status='ready', video=f'{BASE}/video/{ticket}', seconds=15)
            except (OSError, RuntimeError):
                job.update(status='failed')


def build(producer):
    seed = ROOT / '.aurora-seed'
    if not seed.exists():
        with os.fdopen(os.open(seed, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as fp:
            fp.write(secrets.token_hex(32))
    agent = Agent(name='Northstar Aurora', seed=seed.read_text(), port=8114,
                  host='127.0.0.1', report_events=False, enable_agent_inspector=False)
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
            response = producer.submit(json.loads(msg.text()))
        except ValueError as exc:
            response = {'error':str(exc), 'example':EXAMPLE, 'themes':THEMES}
        await ctx.send(sender, ChatMessage(content=[TextContent(json.dumps(response)), EndSessionContent()]))

    agent.include(protocol, publish_manifest=False)
    return agent


async def main():
    producer = Producer()
    agent = build(producer)
    agent.include(agent._protocol)
    agent.start_message_receivers()
    app = web.Application(client_max_size=2048)

    async def submit(request):
        if request.content_type != 'application/json' or request.headers.get('Origin', BASE) != BASE:
            raise web.HTTPForbidden()
        try:
            return web.json_response(producer.submit(await request.json()), status=202)
        except ValueError as exc:
            return web.json_response({'error':str(exc)}, status=400)

    async def get(request):
        key = request.match_info['key']
        job = producer.jobs.get(key)
        if not job:
            raise web.HTTPNotFound()
        if request.path.startswith('/video/'):
            if job['status'] != 'ready':
                raise web.HTTPNotFound()
            return web.FileResponse(FILM / 'out' / f'{key}.mp4')
        return web.json_response(job)

    async def home(request):
        return web.FileResponse(ROOT / 'aurora.html')

    app.router.add_get('/', home)
    app.router.add_post('/jobs', submit)
    app.router.add_get('/jobs/{key}', get)
    app.router.add_get('/video/{key}', get)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, '127.0.0.1', 8061).start()
    print(BASE, agent.address, flush=True)
    await asyncio.Event().wait()


if __name__ == '__main__':
    asyncio.run(main())
