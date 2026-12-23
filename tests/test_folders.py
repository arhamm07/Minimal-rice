from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import palette

SVG = b'<svg>#5294e2 #4877b1 #1d344f #e4e4e4 #ffffff</svg>'
SAGE = b'<svg>#add7c7 #577f77 #263e3c #d3dce2 #ffffff</svg>'


class FolderTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        source = self.home / 'system'
        source_patch = patch.object(palette, 'PAPIRUS', source)
        source_patch.start()
        self.addCleanup(source_patch.stop)
        self.root = self.home / '.local/share/icons/Papirus-Dark'
        self.icons = []
        for name in ('48x48/places/folder.svg', '16x16@2x/places/folder-music.svg',
                     '48x48/places/folder-downloads.svg', '32x32/places/user-home.svg'):
            path = source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(SVG)
            self.icons.append(self.root / name)
        self.colors = palette.dynamic('98a8d7')

    def test_existing_sage_and_special_icons_round_trip(self):
        for p in self.icons:
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(SAGE)
        palette.install(self.home, self.colors)
        for p in self.icons:
            self.assertIn(b'#98a8d7', p.read_bytes())
            self.assertIn(b'#20232d', p.read_bytes())
            self.assertIn(b'#ffffff', p.read_bytes())
            self.assertEqual((palette.PAPIRUS / p.relative_to(self.root)).read_bytes(), SVG)
        with patch.object(palette, 'folder_changes', side_effect=AssertionError):
            palette.install(self.home, self.colors)
        palette.install(self.home, palette.SAGE)
        for p in self.icons:
            self.assertEqual(p.read_bytes(), SAGE)

    def test_setup_preserves_custom_icons_and_links(self):
        custom, linked, third, fourth = self.icons
        for p in self.icons:
            p.parent.mkdir(exist_ok=True, parents=True)
        custom.write_bytes(b'custom')
        linked.symlink_to(custom)
        other = custom.with_name('application.svg')
        other.write_bytes(SAGE)
        palette.install(self.home, self.colors)
        self.assertEqual(custom.read_bytes(), b'custom')
        self.assertTrue(linked.is_symlink())
        self.assertEqual(other.read_bytes(), SAGE)
        self.assertIn(b'#98a8d7', third.read_bytes())

    def test_failure_rolls_back_new_and_existing_icons(self):
        icon = self.icons[0]
        icon.parent.mkdir(parents=True)
        icon.write_bytes(SAGE)
        write = palette.write
        def fail(path, data):
            if path == self.home / palette.STATE:
                raise OSError('full')
            write(path, data)
        with patch.object(palette, 'write', side_effect=fail), self.assertRaises(OSError):
            palette.install(self.home, self.colors)
        self.assertEqual(icon.read_bytes(), SAGE)
        self.assertFalse(any(p.exists() for p in self.icons[1:]))
