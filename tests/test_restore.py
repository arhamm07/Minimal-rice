import importlib.util
from pathlib import Path
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('restore', ROOT/'scripts/restore.py')
restore = importlib.util.module_from_spec(spec)
spec.loader.exec_module(restore)


class RestoreTests(unittest.TestCase):
    def test_preview_restore_and_undo(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            restore.restore(home)
            self.assertEqual(list(home.iterdir()), [])
            gtk = home/'.config/gtk-4.0/gtk.css'
            gtk.parent.mkdir(parents=True)
            original = home/'original.css'
            original.write_text('old style')
            gtk.symlink_to(original)
            foot = home/'.config/foot/foot.ini'
            foot.parent.mkdir()
            foot.write_text('old settings')
            backup = restore.restore(home, True)
            image = home/'.local/state/minimal-shell/ridgeline.png'
            self.assertTrue(image.is_file())
            image.unlink()
            self.assertFalse(gtk.is_symlink())
            self.assertEqual(original.read_text(), 'old style')
            self.assertTrue((home/'.local/bin/minimal-lock').stat().st_mode & 0o100)
            for qt in ('qt5ct', 'qt6ct'):
                directory = home/'.config'/qt
                self.assertIn(str(directory/'colors/minimal-slate.conf'),
                              (directory/(qt+'.conf')).read_text())
            self.assertIsNone(restore.restore(home, True))
            self.assertTrue(image.is_file())
            restore.undo(home, backup)
            self.assertEqual(gtk.readlink(), original)
            self.assertEqual(foot.read_text(), 'old settings')
            self.assertFalse((home/'.config/hypr/hyprland.lua').exists())

    def test_newer_edits_block_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            backup = restore.restore(home, True)
            file = home/'.config/hypr/hyprland.lua'
            file.write_text('my edits')
            with self.assertRaises(RuntimeError):
                restore.undo(home, backup)
            self.assertEqual(file.read_text(), 'my edits')
            self.assertTrue((home/'.config/fuzzel/fuzzel.ini').exists())

    def test_local_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            keys = home/'.config/hypr/keybinds.lua'
            keys.parent.mkdir(parents=True)
            keys.write_text('custom shortcuts')
            shell = home/'.config/quickshell/minimal'
            shell.mkdir(parents=True)
            (shell/'shell.qml').write_text('shell')
            (shell/'unrelated.txt').write_text('ignore')
            palette = home/'.local/state/minimal-shell/palette.json'
            palette.parent.mkdir(parents=True)
            palette.write_text('{}')
            archive = restore.archive(home)
            self.assertEqual(archive.stat().st_mode & 0o077, 0)
            with tarfile.open(archive) as tar:
                self.assertEqual(set(tar.getnames()), {
                    '.local/state/minimal-shell/palette.json', '.config/hypr/keybinds.lua', '.config/quickshell/minimal/shell.qml'})
                self.assertEqual(tar.extractfile('.config/hypr/keybinds.lua').read(), b'custom shortcuts')

    def test_snapshot_inventory(self):
        self.assertEqual(set(restore.sources().values()),
                         {p for p in (ROOT/'config').rglob('*') if p.is_file()}
                         | {ROOT/'integration/minimal-lock'})
