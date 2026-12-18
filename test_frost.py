import io
import json
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from frost import build_stage


class FrostTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_photo_and_binary_scene(self):
        photo = Image.new("RGB", (145, 240), "red")
        ImageDraw.Draw(photo).rectangle((0, 0, 50, 55), "green")
        photo.save(self.folder / "input.png")
        result = build_stage(self.folder, {"brand": "Bakery", "product": "Pudding"})
        json.dumps(result, allow_nan=False)
        with Image.open(self.folder / "product.png") as im:
            self.assertEqual(im.size, (1280, 720))
            self.assertEqual(im.mode, "RGB")
            left, top, right, bottom = result["photo_bounds"]
            self.assertEqual(left + right, 1280)
            self.assertLess(bottom, 720 * 0.78)
            crop = im.crop((left, top, right, bottom))
            self.assertEqual(
                crop.tobytes(),
                photo.resize(crop.size, Image.Resampling.LANCZOS).tobytes(),
            )
            self.assertLess(
                im.crop((0, 562, 1280, 720)).convert("L").getextrema()[1], 100
            )

        raw = (self.folder / "stage.glb").read_bytes()
        magic, version, total, n, tag = struct.unpack_from("<4sIII4s", raw)
        self.assertEqual((magic, version, total, tag), (b"glTF", 2, len(raw), b"JSON"))
        doc = json.loads(raw[20 : 20 + n])
        binary = raw[28 + n :]
        self.assertEqual(
            struct.unpack_from("<I4s", raw, 20 + n), (len(binary), b"BIN\0")
        )
        self.assertEqual(doc["buffers"], [{"byteLength": len(binary)}])
        views = []
        for v in doc["bufferViews"]:
            start = v["byteOffset"]
            self.assertEqual(start % 4, 0)
            views.append(binary[start : start + v["byteLength"]])
            self.assertEqual(len(views[-1]), v["byteLength"])
        count = 0
        for primitive in doc["meshes"][0]["primitives"]:
            attrs = primitive["attributes"]
            vertices = doc["accessors"][attrs["POSITION"]]["count"]
            self.assertEqual(vertices % 3, 0)
            count += vertices
            for idx in attrs.values():
                accessor = doc["accessors"][idx]
                self.assertEqual(accessor["count"], vertices)
                self.assertEqual(
                    len(views[accessor["bufferView"]]),
                    vertices * 4 * int(accessor["type"][-1]),
                )
            mat = doc["materials"][primitive["material"]]
            if mat["name"] == "Photo":
                self.assertIn("TEXCOORD_0", attrs)
                texture = mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]
                image = doc["images"][doc["textures"][texture]["source"]]
                with Image.open(io.BytesIO(views[image["bufferView"]])) as embedded:
                    self.assertEqual(embedded.tobytes(), photo.tobytes())
        self.assertIn("Photo", [m["name"] for m in doc["materials"]])
        self.assertEqual(count, result["geometry"]["vertices"])
        self.assertGreater(count, 1000)

    def test_bakery_fallback(self):
        result = build_stage(self.folder, {})
        self.assertEqual(result["source"], "11-04.jpg")
        self.assertTrue((self.folder / "stage.glb").is_file())
        with Image.open(self.folder / "product.png") as im:
            self.assertEqual(im.size, (1280, 720))
            im.verify()
