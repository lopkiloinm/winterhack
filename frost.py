"""Offline Christmas product photography set and self-contained glTF export."""

import io
import json
import math
import random
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps


SAMPLE = Path(__file__).resolve().parent / "film/out/factory/11-04.jpg"
SIZE = (1280, 720)
GOLD = (238, 178, 89)
PINE = (9, 53, 57)
SNOW = (192, 222, 238)


def _gradient(stops):
    strip = Image.new("RGB", (1, SIZE[1]))
    for (top, a), (bottom, b) in zip(stops, stops[1:]):
        for y in range(top, bottom):
            strip.putpixel(
                (0, y),
                tuple(
                    round(i + (j - i) * (y - top) / (bottom - top))
                    for i, j in zip(a, b)
                ),
            )
    return strip.resize(SIZE)


def _glow(im, x, y, radius, color, strength):
    mask = ImageOps.invert(Image.radial_gradient("L")).resize((2 * radius, 2 * radius))
    mask = mask.point(lambda v: strength * (v / 255) ** 2)
    im.paste(color, (x - radius, y - radius, x + radius, y + radius), mask)


def _fir(draw, rng, x, base, height, shade, snowy=False):
    # Overlapping, drooping sprays rather than a stack of straight triangles.
    top = base - height
    draw.line((x, top, x, base), shade, max(1, height // 30))
    for i in range(1, 30):
        y = top + height * i / 32
        span = height * (0.016 + 0.19 * i / 30)
        for sign in (-1, 1):
            reach = sign * span * rng.uniform(0.72, 1.17)
            tip = y + height * rng.uniform(0.035, 0.09)
            points = [(x, y - height * 0.055), (x + reach, tip)]
            for j in range(10, 0, -1):
                points.append(
                    (x + reach * j / 11, tip + height * rng.uniform(0, 0.034))
                )
            draw.polygon(points, shade)
            if snowy and i % 3 == 0:
                draw.polygon(
                    [
                        (x, y - height * 0.055),
                        (x + reach, tip),
                        (x + reach * 0.59, tip - height * 0.006),
                        (x, y),
                    ],
                    rng.choice([(72, 116, 141), (127, 166, 188), SNOW]),
                )


def _sky(rng):
    sky = _gradient(
        [
            (0, (4, 13, 34)),
            (275, (18, 78, 95)),
            (460, (154, 194, 206)),
            (720, (25, 56, 82)),
        ]
    )
    _glow(sky, 640, 295, 550, (134, 236, 203), 178)
    d = ImageDraw.Draw(sky)
    for _ in range(650):
        d.point(
            (rng.randrange(1280), rng.randrange(430)),
            rng.choice([SNOW, (81, 150, 154)]),
        )
    for color, h in [((51, 100, 116), 140), ((18, 60, 77), 225)]:
        for x in range(0, 1340, 21):
            _fir(d, rng, x, 510, rng.randint(h // 2, h), color)
    sky = sky.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(sky)
    for side in (-1, 1):
        prev = None
        for i in range(28):
            t = i / 27
            x = round(640 + side * (640 - 495 * t))
            y = round(29 + 46 * math.sin(math.pi * t) - 44 * t)
            if i:
                d.line((prev, (x, y)), (30, 47, 52), 2)
            prev = (x, y)
            _glow(sky, x, y, rng.randint(22, 48), (255, 142, 38), 155)
            d.ellipse((x - 3, y - 3, x + 3, y + 3), (255, 239, 176))
    return sky.filter(ImageFilter.GaussianBlur(2))


def _still(photo, box, sky, trees, rng):
    im = sky.copy()
    d = ImageDraw.Draw(im)
    lights = []
    for x, base, h in trees:
        _fir(d, rng, x, base, h, PINE, True)
        for i in range(h // 11):
            t = rng.uniform(0.13, 0.97)
            lights.append(
                (round(x + 0.17 * h * t * math.sin(t * 32)), round(base - h + h * t))
            )
    d.polygon(
        [(0, 445), (330, 472), (800, 463), (1280, 425), (1280, 720), (0, 720)],
        (154, 191, 210),
    )
    bank = _gradient(
        [
            (0, SNOW),
            (484, SNOW),
            (540, (72, 110, 141)),
            (603, (13, 36, 63)),
            (720, (3, 10, 26)),
        ]
    )
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).ellipse((-550, 476, 1830, 1050), 255)
    im.paste(bank, mask=mask)
    for x, y in lights:
        _glow(im, x, y, 26, (255, 148, 35), 184)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), (255, 237, 167))
    for _ in range(560):
        x, y = rng.randrange(1280), rng.randrange(555)
        r = rng.choice([0, 1, 1, 2])
        d.ellipse((x - r, y - r, x + r + 1, y + r + 1), (225, 245, 255))
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    for _ in range(40):
        x = rng.choice([rng.randrange(190), rng.randrange(1090, 1280)])
        _glow(im, x, rng.randrange(540), rng.randrange(11, 60), (255, 199, 106), 114)
    left, top, right, bottom = box
    shadow = Image.new("L", SIZE)
    ImageDraw.Draw(shadow).ellipse((left - 60, 491, right + 60, 538), 210)
    im.paste((3, 21, 41), (0, 0, *SIZE), shadow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((left - 32, 493, right + 32, 517), 7, (47, 24, 28), GOLD, 2)
    d.rounded_rectangle((left - 29, 495, right + 29, 502), 4, (255, 213, 131))
    for margin, color in [
        (14, (62, 33, 24)),
        (12, GOLD),
        (10, (255, 232, 163)),
        (8, (111, 57, 31)),
        (6, (12, 41, 46)),
        (2, GOLD),
    ]:
        d.rounded_rectangle(
            (left - margin, top - margin, right + margin - 1, bottom + margin - 1),
            margin,
            color,
        )
    for x, y in [(left - 9, top - 9), (right + 9, bottom + 9)]:
        _glow(im, x, y, 72, (255, 202, 92), 175)
        d.polygon(
            [
                (x - 36, y),
                (x - 2, y - 2),
                (x, y - 23),
                (x + 2, y - 2),
                (x + 36, y),
                (x + 2, y + 2),
                (x, y + 23),
                (x - 2, y + 2),
            ],
            (255, 251, 211),
        )
    im.paste(
        photo.resize((right - left, bottom - top), Image.Resampling.LANCZOS),
        (left, top),
    )
    return im


class _Scene:
    """Batch flat-shaded triangles by material. Coordinates in metres, Y up."""

    def __init__(self):
        self.parts = {}

    def face(self, name, *points):
        vertices = self.parts.setdefault(name, [])
        for i in range(1, len(points) - 1):
            a, b, c = points[0], points[i], points[i + 1]
            x, y, z = (j - k for j, k in zip(b, a))
            u, v, w = (j - k for j, k in zip(c, a))
            n = (y * w - z * v, z * u - x * w, x * v - y * u)
            length = math.hypot(*n)
            normal = tuple(t / length for t in n)
            for p in (a, b, c):
                vertices.append((*p, *normal))

    def box(self, name, x, y, z, width, height, depth):
        a, b = x - width / 2, x + width / 2
        c, d = y - height / 2, y + height / 2
        e, f = z - depth / 2, z + depth / 2
        front = [(a, c, f), (b, c, f), (b, d, f), (a, d, f)]
        back = [(px, py, e) for px, py, _ in front]
        self.face(name, *front)
        self.face(name, *reversed(back))
        for i in range(4):
            self.face(name, front[i - 1], back[i - 1], back[i], front[i])

    def cone(self, name, x, y, z, radius, height, sides):
        ring = [
            (
                x + radius * math.cos(i * math.tau / sides),
                y,
                z + radius * math.sin(i * math.tau / sides),
            )
            for i in range(sides)
        ]
        self.face(name, *ring)
        for i in range(sides):
            self.face(name, ring[i], ring[i - 1], (x, y + height, z))


def _model(box, trees, rng):
    scene = _Scene()
    left, top, right, bottom = box
    x, lo, hi = (right - left) / 200, (720 - bottom) / 100, (720 - top) / 100
    scene.face("Photo", (-x, lo, 0), (x, lo, 0), (x, hi, 0), (-x, hi, 0))
    scene.face("Dusk", (-8, -1, -6), (8, -1, -6), (8, 8, -6), (-8, 8, -6))
    scene.box("Brass", 0, (lo + hi) / 2, -0.091, 2 * x + 0.26, hi - lo + 0.26, 0.18)
    scene.box("Walnut", 0, 2.12, 0, 2 * x + 0.6, 0.25, 0.8)
    scene.box("Brass", 0, 2.23, 0, 2 * x + 0.65, 0.06, 0.83)
    for px, base, h in trees:
        tx, ty, tz = (px - 640) / 100, (720 - base) / 100, rng.uniform(-4, -1)
        scene.box("Walnut", tx, 2, tz, 0.13, 1.8, 0.13)
        for level in range(6):
            radius = (0.21 - 0.028 * level) * h / 100
            y = ty + level * h * 0.0014
            scene.cone("Fir", tx, y, tz, radius, h * 0.003, 12)
            scene.cone("Snow", tx, y + h * 0.00065, tz, radius * 0.83, h * 0.0025, 12)
            for j in range(7):
                angle = j * math.tau / 7 + level
                scene.cone(
                    "Lights",
                    tx + radius * math.cos(angle),
                    y + 0.03,
                    tz + radius * math.sin(angle),
                    0.045,
                    0.09,
                    6,
                )
    rows = []
    for j in range(25):
        z = j * 0.6 - 5.8
        row = []
        for i in range(33):
            x = (i - 16) * 0.5
            slope = 0.27 if z > 0 else 0.065
            y = (
                2.04
                - slope * z
                + 0.1 * math.sin(x + z) * min(1, abs(z))
                + rng.uniform(-0.03, 0.03)
            )
            row.append((x, y, z))
            if i and j:
                scene.face("Snow", rows[-1][i - 1], row[i - 1], row[i], rows[-1][i])
        rows.append(row)
    for _ in range(240):
        scene.cone(
            "Snow",
            rng.uniform(-7, 7),
            rng.uniform(2.4, 7.5),
            rng.uniform(-5, -0.3),
            rng.uniform(0.012, 0.032),
            0.045,
            4,
        )
    return scene


def _export(path, scene, photo, sky):
    blob = bytearray()
    views, accessors, images, materials, primitives = [], [], [], [], []

    def view(payload):
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(payload)})
        blob.extend(payload)
        blob.extend(b"\0" * (-len(blob) % 4))
        return len(views) - 1

    def attribute(values):
        columns = list(zip(*values))
        pack = struct.Struct("<" + "f" * len(columns)).pack
        idx = view(b"".join(pack(*row) for row in values))
        accessors.append(
            {
                "bufferView": idx,
                "componentType": 5126,
                "count": len(values),
                "type": f"VEC{len(columns)}",
                "min": list(map(min, columns)),
                "max": list(map(max, columns)),
            }
        )
        return len(accessors) - 1

    colors = {
        "Snow": SNOW,
        "Brass": GOLD,
        "Fir": PINE,
        "Walnut": (81, 39, 25),
        "Lights": GOLD,
    }
    for name, vertices in scene.parts.items():
        attrs = {
            "POSITION": attribute([p[:3] for p in vertices]),
            "NORMAL": attribute([p[3:] for p in vertices]),
        }
        pbr = {
            "metallicFactor": 0.45 if name == "Brass" else 0,
            "roughnessFactor": 0.72,
        }
        mat = {"name": name, "pbrMetallicRoughness": pbr}
        if name in ("Photo", "Dusk"):
            buf = io.BytesIO()
            (photo if name == "Photo" else sky).save(buf, "PNG")
            pbr["baseColorTexture"] = {"index": len(images)}
            images.append({"bufferView": view(buf.getvalue()), "mimeType": "image/png"})
            attrs["TEXCOORD_0"] = attribute(
                [(0, 1), (1, 1), (1, 0), (0, 1), (1, 0), (0, 0)]
            )
            mat["extensions"] = {"KHR_materials_unlit": {}}
        else:
            pbr["baseColorFactor"] = [(v / 255) ** 2.2 for v in colors[name]] + [1]
            if name == "Lights":
                mat["emissiveFactor"] = [1, 0.55, 0.12]
        primitives.append({"attributes": attrs, "material": len(materials)})
        materials.append(mat)
    camera = {
        "type": "orthographic",
        "orthographic": {"xmag": 6.4, "ymag": 3.6, "znear": 0.1, "zfar": 30},
    }
    eye = [0, 3.6, 12]
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"mesh": 0}, {"camera": 0, "translation": eye}],
        "cameras": [camera],
        "meshes": [{"primitives": primitives}],
        "materials": materials,
        "images": images,
        "textures": [{"source": i} for i in range(len(images))],
        "extensionsUsed": ["KHR_materials_unlit"],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    header = json.dumps(doc, separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    with path.open("wb") as out:
        out.write(
            struct.pack(
                "<4sIII4s",
                b"glTF",
                2,
                28 + len(header) + len(blob),
                len(header),
                b"JSON",
            )
        )
        out.write(header)
        out.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        out.write(blob)
    return {**camera, "position": eye, "target": [0, 3.6, 0]}


def build_stage(folder: Path, data: dict) -> dict:
    """Keep lettering in the video overlay; never crop or paint over the product."""
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "input.png"
    if not source.exists():
        source = SAMPLE
    with Image.open(source) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
    photo.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
    scale = min(794 / photo.width, 396 / photo.height)
    width, height = [max(2, 2 * round(v * scale / 2)) for v in photo.size]
    box = (640 - width // 2, 484 - height, 640 + width // 2, 484)
    rng = random.Random(str(data.get("brand", "")) + ":" + str(data.get("product", "")))
    trees = [
        (210, 462, 246),
        (1070, 451, 258),
        (64, 470, 400),
        (1210, 460, 378),
        (151, 489, 295),
        (1122, 482, 309),
    ]
    sky = _sky(rng)
    still = folder / "product.png"
    model = folder / "stage.glb"
    _still(photo, box, sky, trees, rng).save(still)
    scene = _model(box, trees, rng)
    camera = _export(model, scene, photo, sky)
    vertices = sum(map(len, scene.parts.values()))
    return {
        "source": source.name,
        "image": still.name,
        "model": model.name,
        "width": SIZE[0],
        "height": SIZE[1],
        "photo_bounds": list(box),
        "bytes": {p.name: p.stat().st_size for p in (still, model)},
        "camera": camera,
        "geometry": {
            "trees": len(trees),
            "vertices": vertices,
            "triangles": vertices // 3,
            "materials": len(scene.parts),
            "textures": 2,
        },
    }
