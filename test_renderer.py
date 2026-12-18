import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from renderer import CLIPS, FPS, SIZE, analyze, inspect_ad, render


def checksums(path, stream):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-map', stream,
                                   '-c', 'copy', '-f', 'framemd5', '-'])
    return [line for line in raw.splitlines() if not line.startswith(b'#')]


class RendererTests(unittest.TestCase):
    def test_reference(self):
        info = analyze(CLIPS / '11.mp4')
        self.assertAlmostEqual(info['duration'], 15, delta=.1)
        self.assertTrue(info['cuts'], info)
        self.assertTrue(0 < info['opening_brightness'] < 255)
        self.assertTrue(2 <= info['recommended_cut'] <= 4)

    def test_holly(self):
        with Image.open(CLIPS.parent / '11-04.jpg') as image:
            self.check_spot(image.convert('RGB').resize(SIZE), True, 2.625)

    def test_bright_still(self):
        image = Image.new('RGB', SIZE, '#fffbe6')
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((450, 140, 830, 500), 32, fill='#dd2840')
        draw.rectangle((610, 140, 670, 500), fill='#ffcc58')
        self.check_spot(image, False, 4.0)

    def check_spot(self, image, template, seconds):
        data = dict(brand='Holly’s Bakery', product='Gingerbread Cottage', goal='Sales',
                    tagline='Build a little magic.', cta='Order today',
                    opening_seconds=seconds, template=template)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            image.save(folder / 'product.png')
            draft = render(folder, data).rename(folder / 'first.mp4')
            cache, = folder.glob('body-*.mp4')
            stamp = cache.stat().st_mtime_ns
            revised = render(folder, data, revision=True).rename(folder / 'second.mp4')
            self.assertEqual(cache.stat().st_mtime_ns, stamp)
            before, after = (inspect_ad(p, folder) for p in (draft, revised))
            self.assertFalse(before['approved'], before)
            self.assertFalse(before['product_visible'])
            self.assertEqual(len(before['issues']), 1, before)
            self.assertTrue(after['approved'], after)
            self.assertTrue(after['product_visible'])
            a, b = (checksums(p, 'v') for p in (draft, revised))
            cut = round(seconds * FPS)
            self.assertEqual(len(a), 15 * FPS)
            self.assertNotEqual(a[:cut], b[:cut])
            self.assertEqual(a[cut:], b[cut:])
            self.assertEqual(checksums(draft, 'a'), checksums(revised, 'a'))
            Image.new('RGB', SIZE, 'blue').save(folder / 'product.png')
            self.assertFalse(inspect_ad(revised, folder)['approved'])


if __name__ == '__main__':
    unittest.main()
