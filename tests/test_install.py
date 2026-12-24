import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import install, restore, palette


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_preview_repeat_and_undo(self):
        files = install.profile(self.home)
        restore.apply_files(self.home, files)
        self.assertEqual(list(self.home.iterdir()), [])
        backup = restore.apply_files(self.home, files, True)
        self.assertTrue(palette.live_gtk(self.home))
        for version in ('3.0','4.0'):
            self.assertIn(b'gtk-theme-name=Minimal-Slate-A', files[f'.config/gtk-{version}/settings.ini'])
        self.assertNotIn(b'HDMI', files['.config/hypr/monitors.lua'])
        self.assertIn(b'.local/bin/qs', files['.config/systemd/user/minimal-shell.service'])
        self.assertTrue((self.home/'.local/bin/qs').stat().st_mode & 0o100)
        self.assertIsNone(restore.apply_files(self.home, install.profile(self.home), True))
        restore.undo(self.home, backup)
        self.assertFalse((self.home/'.local/bin/qs').exists())

    def test_existing_config_blocks_all_writes(self):
        path = self.home/'.config/kitty/kitty.conf'
        path.parent.mkdir(parents=True)
        path.write_text('personal')
        with self.assertRaises(RuntimeError):
            restore.apply_files(self.home, install.profile(self.home), True, replace_existing=False)
        self.assertEqual(path.read_text(), 'personal')
        self.assertFalse((self.home/'.local/bin/qs').exists())

    def test_local_runtime_and_custom_prompt(self):
        qs = self.home/'.local/bin/qs'
        qs.parent.mkdir(parents=True)
        qs.symlink_to('/bin/sh')
        (self.home/'.zshrc').write_text('my prompt')
        files = install.profile(self.home, dock=True)
        self.assertNotIn('.local/bin/qs', files)
        self.assertNotIn('.zshrc', files)
        self.assertIn(b'HDMI', files['.config/hypr/monitors.lua'])

    @patch('scripts.install.subprocess.run')
    def test_missing_packages_block_apply(self, run):
        run.return_value.returncode = 127
        run.return_value.stdout = 'grim\n'
        with self.assertRaises(RuntimeError):
            install.dependencies(self.home, True)
        self.assertEqual(run.call_count, 1)
