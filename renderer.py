"""Local, frame-accurate holiday spots and reference-based opening QC."""

import hashlib
import json
import random
import subprocess
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

FILM = Path(__file__).resolve().parent / 'film'
CLIPS = FILM / 'out/factory/clips'
SCORE = FILM / 'public/Instrumental.mp3'
FPS = 24
SIZE = (1280, 720)
SAMPLE = (96, 54)


def _ffmpeg(*args):
    return subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', *args],
                          check=True, stdout=subprocess.PIPE).stdout


def _probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))


def _samples(path, fps, seconds):
    raw = _ffmpeg('-t', str(seconds), '-i', path, '-vf',
                  f'fps={fps},scale=96:54:flags=area', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-')
    stride = SAMPLE[0] * SAMPLE[1] * 3
    for offset in range(0, len(raw), stride):
        yield Image.frombytes('RGB', SAMPLE, raw[offset:offset + stride])


def _distance(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def analyze(path: Path) -> dict:
    """Sample the first minute at 8 Hz. Brightness is mean first-second luma, 0–255."""
    duration = float(_probe(path)['format']['duration'])
    cuts, light = [], []
    previous = None
    for i, frame in enumerate(_samples(path, 8, 60)):
        if i < 8:
            light.append(ImageStat.Stat(frame.convert('L')).mean[0])
        if previous is not None and _distance(previous, frame) > 32:
            if not cuts or i / 8 - cuts[-1] >= 0.5:
                cuts.append(i / 8)
        previous = frame
    if not light:
        raise ValueError('No video frames found')
    candidates = [t for t in cuts if 2 <= t <= 4]
    return {'duration': round(duration, 3), 'cuts': cuts,
            'opening_brightness': round(sum(light) / len(light), 1),
            'recommended_cut': min(candidates, key=lambda t: abs(t - 3), default=3.0)}


def _font(text, size, width, serif=False):
    fonts = Path('/System/Library/Fonts')
    face = fonts / ('Supplemental/Georgia Italic.ttf' if serif else 'Avenir Next.ttc')
    if not face.exists():
        face = 'DejaVuSerif.ttf' if serif else 'DejaVuSans-Bold.ttf'
    font = ImageFont.truetype(str(face), size, index=2 if str(face).endswith('.ttc') else 0)
    if font.getlength(text) > width:
        font = font.font_variant(size=max(1, int(size * width / font.getlength(text))))
    return font


def _title(path, brand, headline, cta=''):
    # A spruce scrim leaves the center clear even on high-key pack shots.
    plate = Image.new('RGBA', SIZE)
    draw = ImageDraw.Draw(plate)
    for y in range(410, 720):
        alpha = int(244 * (1 - (1 - (y - 410) / 310) ** 2))
        draw.line((0, y, 1280, y), fill=(4, 28, 30, alpha))
    gold, ivory = '#ffda93', '#fff9ea'
    label = brand.upper()
    font = _font(label, 24, 860)
    center = 515 if cta else 552
    draw.text((640, center), label, font=font, fill=gold, anchor='mm',
              stroke_width=1, stroke_fill='#193433')
    for sign in (-1, 1):
        x = 640 + sign * (font.getlength(label) / 2 + 26)
        draw.line((x, center, x + sign * 68, center), fill=gold, width=1)
        draw.polygon([(x-5, center), (x, center-8), (x+5, center), (x, center+8)], fill=gold)
    draw.text((640, center + 65), headline, font=_font(headline, 64, 1130, True),
              anchor='mm', fill=ivory, stroke_width=1, stroke_fill='#133739')
    if cta:
        font = _font(cta, 24, 830)
        w = font.getlength(cta) / 2 + 35
        draw.rounded_rectangle((640-w, 636, 640+w, 690), 27, fill=gold)
        draw.text((640, 662), cta, font=font, fill='#092f31', anchor='mm')
    plate.save(path)


def _snow(path):
    rng = random.Random(25)
    layer = Image.new('RGBA', (1400, 1100))
    draw = ImageDraw.Draw(layer)
    for _ in range(230):
        x, y = rng.randrange(1400), rng.randrange(1100)
        r = rng.choice([1, 1, 2, 3])
        draw.ellipse((x-r, y-r, x+r, y+r), fill=(255, 248, 220, rng.randrange(45, 176)))
    layer.save(path)


def _shot(out, source, frames, title=None, zoom=None):
    inputs = ['-i', source]
    base = f'fps={FPS}'
    if zoom:
        # Oversample before zoompan so integer crop coordinates don't visibly judder.
        start, end = zoom
        base = (f'scale=3840:2160,format=yuv444p,zoompan=z={start}+({end-start})*on/{frames}:'
                f'x=iw/2-iw/zoom/2:y=ih/2-ih/zoom/2:d={frames}:s=1280x720:fps={FPS}')
    graph = f'[0:v]{base},setsar=1,format=yuv420p[scene]'
    if title:
        inputs += ['-i', title]
        if zoom:
            inputs += ['-i', out.parent / 'snow.png']
            graph += (f';[2:v]loop=loop=-1:size=1,setpts=N/({FPS}*TB),'
                      'crop=1280:720:100-8*t:370-38*t[flakes];'
                      '[scene][flakes]overlay=shortest=1[still]')
        scene = 'still' if zoom else 'scene'
        graph += (f';[1:v]loop=loop=-1:size=1,setpts=N/({FPS}*TB),'
                  f'fade=in:n=9:alpha=1[copy];[{scene}][copy]overlay=shortest=1[ad]')
    _ffmpeg(*inputs, '-filter_complex', graph, '-map', '[ad]' if title else '[scene]',
            '-frames:v', str(frames), '-r', str(FPS), '-c:v', 'libx264', '-preset',
            'veryfast', '-crf', '17', '-bf', '0', '-an', out)


def _join(work, parts, out, score=False):
    playlist = work / 'shots.txt'
    playlist.write_text(''.join(f'file {p.name}\n' for p in parts))
    audio = ['-i', SCORE, '-map', '0:v', '-map', '1:a', '-af',
             'afade=out:st=14.35:d=0.65', '-c:a', 'aac', '-b:a', '192k', '-t', '15'] if score else []
    _ffmpeg('-f', 'concat', '-i', playlist, *audio, '-c:v', 'copy', '-movflags', '+faststart', out)


def render(folder: Path, data: dict, revision: bool = False) -> Path:
    """Reuse the encoded body across revisions; only the opening video changes."""
    product = folder / 'product.png'
    opening = round(FPS * min(4, max(2, float(data['opening_seconds']))))
    brand, name, tagline, cta = (' '.join(data[k].split()) for k in ('brand', 'product', 'tagline', 'cta'))
    bakery = data['template']
    key = hashlib.sha256(product.read_bytes())
    key.update(json.dumps([opening, brand, name, tagline, cta, bakery, 1]).encode())
    cache = folder / f'body-{key.hexdigest()[:16]}.mp4'
    result = folder / ('revised.mp4' if revision else 'draft.mp4')
    with TemporaryDirectory(dir=folder) as tmp:
        work = Path(tmp)
        intro, body, plate = work / 'intro.mp4', work / 'body.mp4', work / 'title.png'
        _snow(work / 'snow.png')
        if revision:
            _title(plate, brand, name)
            _shot(intro, product, opening, plate, (1, 1.055))
        else:
            _shot(intro, CLIPS / '02.mp4', opening)
        if not cache.exists():
            story, end = work / 'story.mp4', work / 'end.mp4'
            _title(plate, brand, tagline)
            _shot(story, CLIPS / '11.mp4' if bakery else product, 10 * FPS - opening,
                  plate, None if bakery else (1.28, 1.12))
            _title(plate, brand, name, cta)
            _shot(end, product, 5 * FPS, plate, (1, 1.075))
            _join(work, [story, end], body)
            body.replace(cache)
        body.hardlink_to(cache)
        final = work / 'final.mp4'
        _join(work, [intro, body], final, score=True)
        final.replace(result)
    return result


def inspect_ad(path: Path, folder: Path) -> dict:
    """Measure the delivered file, including three pre-cut product reference matches."""
    issues = []
    report = {'approved': False, 'issues': issues}
    try:
        meta = _probe(path)
        streams = meta['streams']
        video = next(s for s in streams if s['codec_type'] == 'video')
        audio = next((s for s in streams if s['codec_type'] == 'audio'), {})
        duration = float(meta['format']['duration'])
        size = video['width'], video['height']
        fps = float(Fraction(video['avg_frame_rate']))
        audio_duration = float(audio.get('duration', 0))
        report.update(duration=duration, width=size[0], height=size[1], fps=fps,
                      video_codec=video['codec_name'], audio_codec=audio.get('codec_name'),
                      audio_duration=audio_duration, has_audio=bool(audio))
        if abs(duration - 15) > 0.05 or abs(float(video['duration']) - 15) > 0.05:
            issues.append('Expected a 15-second video.')
        if size != SIZE or fps != FPS or video['codec_name'] != 'h264':
            issues.append('Expected 1280×720 H.264 at 24 fps.')
        if audio.get('codec_name') != 'aac' or abs(audio_duration - 15) > 0.1:
            issues.append('Missing or incomplete AAC soundtrack.')
        with Image.open(folder / 'product.png') as image:
            ref = image.convert('RGB').resize(SAMPLE)
        # Exclude titles, allow for a gentle push-in, measure RGB error on a 0–255 scale.
        box = (16, 7, 80, 31)
        refs = [ref.resize(SAMPLE, box=(x, x*9/16, 96-x, 54-x*9/16)).crop(box)
                for x in (0, 1, 2, 3)]
        errors = [round(min(_distance(frame.crop(box), r) for r in refs), 2)
                  for frame in _samples(path, 2, 1.5)]
        threshold = 15
        visible = len(errors) == 3 and max(errors) <= threshold
        report.update(opening_rgb_mae=errors, max_allowed_mae=threshold, product_visible=visible)
        if not visible:
            issues.append('Product not visible in the opening. Lead with the branded product shot.')
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, StopIteration, ZeroDivisionError):
        issues.append('Could not verify the video or product reference.')
    report['approved'] = not issues
    return report
