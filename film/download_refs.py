"""Download reference videos in 720p at a reasonable size, re-runnable with yt-dlp."""
import shutil, subprocess
from pathlib import Path

out = Path(__file__).resolve().parent / 'out' / 'refs'
out.mkdir(parents=True, exist_ok=True)

videos = {
    'airnz-safety-in-hollywood':    dict(id='1dZEUo4bx_M', note='Air NZ Safety in Hollywood - ordered safety instructions inside film genres (5:08)'),
    'airnz-epic-safety':            dict(id='qOw44VFNk8Y', note='Air NZ Most Epic Safety Video (4:38)'),
    'ba-may-we-haveth':             dict(id='ssVe0FaBhUU', note='British Airways 2024 period-drama safety (5:23)'),
    'apple-underdogs':              dict(id='iX-KpCq-R4Q', note='Apple at Work The Underdogs - multi-tool team solving one brief (3:01)'),
    'john-lewis-where-love-lives':  dict(id='z1bRlnyQeDk', note='John Lewis Christmas 2025 - emotional short (2:00)'),
    'airnz-christmas-chase':        dict(id='uRtC4O8tnuQ', note='Air NZ The Great Christmas Chase - festive narrative + instructions (1:30)'),
    'disney-invisible-horse':       dict(id='9TJXo63g6JA', note='Disney Holiday Short: The Invisible Horse (3:22)'),
    'disney-best-christmas-ever':   dict(id='9GlTylX4S7Y', note='Disney Holiday Short: Best Christmas Ever (2:53)'),
    'aardman-flight-before-xmas':   dict(id='zx1JkJm-MKU', note='Shaun the Sheep: Flight Before Christmas (1:53) - Aardman stop-motion'),
    'alphonso-erd: ': None,
}
del videos['alphonso-erd: ']

for name, info in videos.items():
    target = out / f'{name}.mp4'
    if target.exists() and target.stat().st_size > 50_000:
        print(f'exists  {name}')
        continue
    # best 720p mp4 with audio, mp4 container, reasonable size
    args = [
        'yt-dlp', '-f', 'bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/b[height<=720]',
        '--merge-output-format', 'mp4', '--no-playlist', '--retries', '3',
        '-o', str(target), f'https://www.youtube.com/watch?v={info["id"]}',
    ]
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode == 0 and target.exists():
        print(f'done    {name}  {target.stat().st_size//1024} KB')
    else:
        print(f'FAILED  {name}: {result.stderr.strip().splitlines()[-1] if result.stderr else "?"}')
print('Saved to', out)
