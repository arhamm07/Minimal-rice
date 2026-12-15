import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('desktop', ROOT/'integration/apply-desktop.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class DesktopTests(unittest.TestCase):
    def test_preservation_backup_and_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home/'.config/hypr/hyprland.lua'
            config.parent.mkdir(parents=True)
            original = 'monitor_and_workspace_mapping\n' + '\n'.join(installer.REMOVED) + '\nother_bindings\n'
            config.write_text(original)
            kitty = home/'.config/kitty/kitty.conf'
            kitty.parent.mkdir()
            kitty.write_text('font_size 14\n')
            backup = installer.apply(home)
            after = config.read_text()
            self.assertTrue(after.startswith('monitor_and_workspace_mapping\n'))
            self.assertIn('other_bindings\n', after)
            self.assertEqual(after.count(installer.INCLUDE), 1)
            self.assertEqual((backup/'.config/hypr/hyprland.lua').read_text(), original)
            self.assertTrue(kitty.read_text().startswith('font_size 14\n'))
            installer.apply(home)
            self.assertEqual(config.read_text(), after)
            self.assertEqual(kitty.read_text().count('include minimal-slate.conf'), 1)
            self.assertTrue((home/'.local/bin/minimal-lock').stat().st_mode & 0o100)

    def test_unknown_bindings_abort(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home/'.config/hypr/hyprland.lua'
            config.parent.mkdir(parents=True)
            config.write_text('custom')
            with self.assertRaises(RuntimeError):
                installer.apply(home)
            self.assertEqual(config.read_text(), 'custom')
            self.assertFalse(list(home.glob('minimal-desktop-backup-*')))

    def test_conservative_idle_and_native_layout(self):
        idle = (ROOT/'integration/hypridle.conf').read_text()
        self.assertIn('timeout = 600', idle)
        self.assertIn('timeout = 900', idle)
        self.assertIn('inhibit_sleep = 3', idle)
        self.assertNotIn('systemctl suspend', idle)
        self.assertNotIn('ignore_wayland_inhibit = true', idle)
        scroll = (ROOT/'integration/scrolling.lua').read_text()
        self.assertIn('layout = "scrolling"', scroll)
        self.assertIn('wrap_focus = false', scroll)
        self.assertNotIn('hyprpm', scroll)

    def test_lock_helper_without_locking(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            marker = directory/'calls'
            pgrep = directory/'pgrep'
            pgrep.write_text('#!/bin/sh\nexit 1\n')
            pgrep.chmod(0o755)
            locker = directory/'hyprlock'
            locker.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$MOCK_LOCK_CALL"\n')
            locker.chmod(0o755)
            env = {**os.environ, 'PATH': str(directory)+':'+os.environ['PATH'],
                   'HOME': tmp, 'XDG_RUNTIME_DIR': tmp, 'MOCK_LOCK_CALL': str(marker)}
            helper = ROOT/'integration/minimal-lock'
            subprocess.run(['sh', str(helper)], env=env, check=True)
            self.assertEqual(marker.read_text().splitlines(), ['-c', tmp+'/.config/hypr/hyprlock.conf'])
            marker.unlink()
            pgrep.write_text('#!/bin/sh\nexit 0\n')
            subprocess.run(['sh', str(helper)], env=env, check=True)
            self.assertFalse(marker.exists(), 'An already running locker must not be started twice')


if __name__ == '__main__':
    unittest.main()
