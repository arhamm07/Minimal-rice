import colorsys
import configparser
import hashlib
import json
import subprocess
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

    def test_ridgeline_tint_reuse_and_restore(self):
        self.install()
        lock = self.home/'.config/hypr/hyprlock.conf'
        image = self.home/'.local/state/minimal-shell/ridgeline.png'
        for accent in ('9cb8d3', 'd3b69c', '9cb8d3', 'add7c7'):
            colors = palette.SAGE if accent == 'add7c7' else palette.dynamic(accent)
            palette.install(self.home, colors)
            self.assertIn('path = ~/.local/state/minimal-shell/ridgeline.png', lock.read_text())
            self.assertIn('color = rgb(000000)', lock.read_text())
            self.assertIn('placeholder_text = Type to unlock', lock.read_text())
            pixels = subprocess.check_output(['magick', str(image), '-depth', '8', 'rgb:-'])
            self.assertEqual(pixels[:3], bytes(3))
            self.assertEqual(bytes(max(pixels[i::3]) for i in range(3)).hex(), accent)
            modified = image.stat().st_mtime_ns
            palette.install(self.home, colors)
            self.assertEqual(image.stat().st_mtime_ns, modified)

    def test_lock_cache_respects_installer_ownership_and_links(self):
        self.install()
        image = self.home/'.local/state/minimal-shell/ridgeline.png'
        receipt = self.home/palette.RECEIPT
        palette.write(receipt, b'{"files":{}}')
        palette.install(self.home, palette.SAGE)
        self.assertFalse(image.exists())
        receipt.unlink()
        image.symlink_to(self.image)
        palette.install(self.home, palette.SAGE)
        self.assertTrue(image.is_symlink())
        self.assertEqual(self.image.read_bytes(), b'image')

    def test_skip_non_regular_lock_background(self):
        image = self.home/'.local/state/minimal-shell/ridgeline.png'
        image.mkdir(parents=True)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('Not a regular file')):
            palette.cache_lock(self.home, palette.SAGE)

    def test_lock_art_failure_preserves_unlock_and_palette(self):
        self.install()
        colors = palette.dynamic('9cb8d3')
        with patch.object(subprocess, 'run', side_effect=FileNotFoundError):
            palette.install(self.home, colors)
        self.assertEqual(palette.current(self.home), colors)
        lock = (self.home/'.config/hypr/hyprlock.conf').read_text()
        self.assertIn('color = rgb(000000)', lock)
        self.assertIn('input-field {', lock)

    def test_exact_dotted_clock_migrates_and_edits_are_preserved(self):
        path = self.home/'.config/hypr/hyprlock.conf'
        for colors, digest in ((palette.SAGE, '6afc331cf6b783ba4e56'),
                               (palette.dynamic('d3b69c'), 'b98aba470b3b81a5df35')):
            palette.write(self.home/palette.STATE, json.dumps(colors).encode())
            old = palette.previous_ember_file('.config/hypr/hyprlock.conf',
                                              palette.render('hypr/hyprlock.conf', colors), colors)
            dotted = old.replace(b'$TIME12', '●  $TIME12'.encode())
            self.assertTrue(hashlib.sha256(dotted).hexdigest().startswith(digest))
            palette.write(path, dotted + b'\n')
            with self.assertRaisesRegex(RuntimeError, 'Preserving local edits'):
                palette.install(self.home, colors)
            self.assertEqual(path.read_bytes(), dotted + b'\n')
            path.write_bytes(dotted)
            palette.install(self.home, colors)
            self.assertIn('text = $TIME12', path.read_text())

    def test_launcher_and_file_selection_contrast(self):
        self.install()
        for colors in (palette.dynamic('d3b69c'), palette.SAGE):
            with self.subTest(accent=colors['accent']):
                palette.install(self.home, colors)
                config = configparser.ConfigParser()
                config.read(self.home/'.config/fuzzel/fuzzel.ini')
                launcher = config['colors']
                self.assertEqual(launcher['selection'], colors['accent'] + 'ff')
                for key in ('selection-text', 'selection-match'):
                    self.assertGreaterEqual(palette.contrast(launcher[key][:6], colors['accent']), 4.5)
                css = (self.home/'.config/gtk-3.0/gtk.css').read_text()
                for selector in ('.thunar .standard-view iconview:selected',
                                 '.thunar .sidebar treeview.view:selected',
                                 'filechooser placessidebar row:selected'):
                    rule = css.split(selector, 1)[1].split('}', 1)[0]
                    self.assertIn("background: #" + colors['accent'] + ";", rule)
                    self.assertIn('color: #000000;', rule)

    def test_thunar_selected_icon_tint_is_visible(self):
        for colors in (palette.dynamic('d3b69c'), palette.SAGE):
            css = palette.render('gtk-3.0/gtk.css', colors).decode()
            self.assertIn('.thunar .standard-view .view:active {\n'
                          f"    background-color: #{colors['accent']};", css)

    def test_upgrade_previous_ember_files_preserves_local_edits(self):
        # SHA-256 prefixes of files generated from the pre-Ember templates.
        for colors, launcher, lock, gtk, gtk_live in (
            (palette.SAGE, '6f25cbc794f76183cace', 'f35c89867fad6194a6b6',
             '6b120c47aaa79dceeb93', 'fada7c64b85794c0ca95'),
            (palette.dynamic('d3b69c'), 'c991f10ca8fc875f43a3', 'b734681e8127310cb1e8',
             '2dc56bba0684b5e96556', '08ccccb9da6701782104'),
        ):
            for live in (False, True):
                with self.subTest(colors=colors, live=live), TemporaryDirectory() as tmp:
                    home = Path(tmp)
                    palette.write(home/palette.STATE, json.dumps(colors).encode())
                    if live:
                        palette.write(home/'.config/gtk-3.0/gtk.css', palette.GTK_STUB)
                    files = palette.themed_files(colors, live)
                    names = ['.config/fuzzel/fuzzel.ini', '.config/hypr/hyprlock.conf']
                    names += [n for n in files if 'gtk-3.0/' in n and files[n] != palette.GTK_STUB]
                    hashes = [launcher, lock] + ([gtk_live] * 4 if live else [gtk])
                    for name, digest in zip(names, hashes, strict=True):
                        data = palette.previous_ember_file(name, files[name], colors)
                        self.assertTrue(hashlib.sha256(data).hexdigest().startswith(digest), name)
                        palette.write(home/name, data)
                    target = palette.dynamic('9cb8d3')
                    for name in names:
                        path = home/name
                        original = path.read_bytes()
                        path.write_bytes(original + b'\n')
                        with self.assertRaisesRegex(RuntimeError, 'Preserving local edits'):
                            palette.install(home, target)
                        self.assertEqual(path.read_bytes(), original + b'\n')
                        path.write_bytes(original)
                    palette.install(home, target)
                    expected = palette.themed_files(target, live)
                    for name in names:
                        self.assertEqual((home/name).read_bytes(), expected[name])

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

    def test_nearby_hues_keep_their_tint_including_wraparound(self):
        for hue in (7, 8, 23, 207, 359):
            pixel = tuple(round(v * 255) for v in colorsys.hls_to_rgb(hue / 360, .5, 1))
            rgb = bytes.fromhex(palette.choose([pixel] * 20))
            actual = colorsys.rgb_to_hls(*(v / 255 for v in rgb))[0] * 360
            self.assertLess(abs((actual - hue + 180) % 360 - 180), 1)
        rgb = bytes.fromhex(palette.choose([(255, 0, 25), (255, 25, 0)]))
        self.assertEqual(rgb[1], rgb[2])

    def test_low_contrast_cache_is_resampled(self):
        with patch.object(palette, "sample", return_value=[(255, 70, 10)]) as sample:
            expected = palette.extract(self.home, self.image)
            cache, = (self.home/'.cache/minimal-shell/palettes').iterdir()
            cache.write_text("919191")
            self.assertEqual(palette.extract(self.home, self.image), expected)
            self.assertEqual(sample.call_count, 2)

    def test_prompt_matches_muted_color_and_migrates_generated_files(self):
        for colors, old in [(palette.SAGE, '596b78'), (palette.dynamic('9cb8d3'), '747474')]:
            path = self.home/'.config/foot/minimal-slate.ini'
            self.install()
            generated = palette.render('foot/minimal-slate.ini', colors)
            path.write_bytes(generated.replace(('bright0=' + colors['muted']).encode(), ('bright0=' + old).encode()))
            palette.write(self.home/palette.STATE, json.dumps(colors).encode())
            palette.install(self.home, colors)
            self.assertIn('bright0=' + colors['muted'], path.read_text())
            self.assertGreaterEqual(palette.contrast(colors['muted'], colors['background']), 4.5)
