import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import palette


class PaletteTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.image = self.home / "red #1.png"
        self.image.write_bytes(b"image")

    def test_dark_and_saturated_colors_remain_readable(self):
        for pixel in ((10, 26, 55), (245, 5, 5), (10, 225, 50), (15, 0, 255)):
            accent = palette.choose([pixel] * 50)
            self.assertGreaterEqual(palette.contrast(accent, "262626"), 4.5)
            self.assertGreaterEqual(palette.contrast(accent, "000000"), 7)
        self.assertEqual(palette.choose([(66, 66, 66)] * 32), "c5c5c5")

    def test_neutral_background_does_not_hide_color(self):
        accent = bytes.fromhex(palette.choose([(12, 12, 12)] * 90 + [(12, 80, 180)] * 10))
        self.assertGreater(accent[2], accent[0])

    def test_cache_is_invalidated_on_change(self):
        with patch.object(palette, "sample", return_value=[(15, 30, 110)]) as sample:
            first = palette.extract(self.home, self.image)
            self.assertEqual(palette.extract(self.home, self.image), first)
            sample.assert_called_once()
            self.image.write_bytes(b"new image")
            palette.extract(self.home, self.image)
            self.assertEqual(sample.call_count, 2)

    def test_invalid_image_does_not_poison_cache(self):
        with patch.object(palette, "sample", side_effect=OSError):
            self.assertIsNone(palette.extract(self.home, self.image))
        with patch.object(palette, "sample", return_value=[(4, 4, 4)]):
            self.assertEqual(palette.extract(self.home, self.image), "c5c5c5")

    def install(self):
        for name in palette.TARGETS:
            path = self.home / '.config' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((palette.CONFIG / name).read_bytes())

    def test_mpv_controls_use_wallpaper_accent(self):
        self.install()
        palette.install(self.home, palette.dynamic('9cb8d3'))
        controls = (self.home/'.config/mpv/script-opts/osc.conf').read_text()
        self.assertIn('timecode_color=#9cb8d3', controls)
        self.assertIn('background_color=#000000', controls)
        palette.install(self.home, palette.SAGE)
        self.assertIn('buttons_color=#add7c7', (self.home/'.config/mpv/script-opts/osc.conf').read_text())

    def test_apply_and_restore(self):
        self.assertIn('fastfetch/config.jsonc', palette.TARGETS)
        self.install()
        colors = palette.dynamic('9cb8d3')
        palette.install(self.home, colors)
        self.assertEqual(palette.current(self.home), colors)
        for name in palette.TARGETS:
            data = (self.home / '.config' / name).read_text()
            if name.startswith('fastfetch'):
                self.assertIn('38;2;156;184;211', data)
                continue
            self.assertIn('9cb8d3', data)
            self.assertNotIn('add7c7', data)
            if name.startswith('gtk-'):
                self.assertIn('background: #9cb8d3;\n    color: #000000;', data)
        palette.install(self.home, palette.SAGE)
        for name in palette.TARGETS:
            self.assertEqual((self.home / '.config' / name).read_bytes(),
                             (palette.CONFIG / name).read_bytes())

    def test_protect_local_edits(self):
        self.install()
        fuzzel = self.home / '.config/fuzzel/fuzzel.ini'
        fuzzel.write_text('custom settings')
        with self.assertRaisesRegex(RuntimeError, 'fuzzel'):
            palette.install(self.home, palette.dynamic('ccbbaa'))
        self.assertEqual(fuzzel.read_text(), 'custom settings')
        self.assertEqual(palette.current(self.home), palette.SAGE)

    def test_partial_write_rolls_back(self):
        self.install()
        original = palette.write
        def fail(path, data):
            if path.name == 'palette.json':
                raise OSError('full')
            original(path, data)
        with patch.object(palette, 'write', side_effect=fail), self.assertRaises(OSError):
            palette.install(self.home, palette.dynamic('bbddaa'))
        for name in palette.TARGETS:
            self.assertEqual((self.home / '.config' / name).read_bytes(),
                             (palette.CONFIG / name).read_bytes())

    def test_sage_repairs_invalid_palette(self):
        self.install()
        path = self.home / palette.STATE
        palette.write(path, json.dumps(dict(palette.SAGE, background="ffffff")).encode())
        palette.install(self.home, palette.SAGE)
        self.assertEqual(json.loads(path.read_bytes()), palette.SAGE)
