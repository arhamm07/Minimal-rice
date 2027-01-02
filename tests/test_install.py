import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import install, restore, palette, lifecycle as life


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
        path = self.home/'.config/foot/foot.ini'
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
        files = install.profile(self.home, apps={'zsh'})
        self.assertNotIn('.local/bin/qs', files)
        self.assertNotIn('.zshrc', files)
        self.assertNotIn(b'HDMI', files['.config/hypr/monitors.lua'])

    def test_options(self):
        lean = install.profile(self.home)
        self.assertNotIn('.config/mpv/mpv.conf', lean)
        self.assertNotIn(b'kooha', lean[life.KEYS])
        self.assertNotIn(b'clipboard.py', lean[life.KEYS])
        self.assertIn(b'kooha', install.keybinds({'kooha'}))
        with self.assertRaises(ValueError):
            life.expand(['unknown'])

    @patch('scripts.lifecycle.check_session')
    @patch('scripts.lifecycle.enabled', side_effect=lambda name: name == life.CORE[0])
    @patch('scripts.lifecycle.preference', return_value=None)
    @patch('scripts.lifecycle.command')
    @patch('scripts.lifecycle.installed')
    def test_roundtrip(self, packages, command, *_):
        base = set(install.REQUIRED) | {'quickshell', 'mpv'}
        packages.side_effect = [base] + [base | {'kooha', 'gst-plugins-ugly'}] * 6
        def run(*args):
            life.main(self.home, [*args, '--apply'])
        foot = self.home/'.config/foot/foot.ini'
        foot.parent.mkdir(parents=True)
        foot.write_text('original')
        with self.assertRaises(RuntimeError):
            run('install')
        packages.side_effect = [base] + [base | {'kooha', 'gst-plugins-ugly'}] * 6
        run('install', '--with', 'kooha,mpv', '--replace')
        lock = self.home/'.config/hypr/hyprlock.conf'
        self.assertTrue((self.home/'.local/state/minimal-shell/ridgeline.png').is_file())
        colors = palette.dynamic('9cb8d3')
        palette.install(self.home, colors)
        lock.write_bytes(palette.ember_lock(colors))
        run('install')
        self.assertIn('Type to unlock', lock.read_text())
        run('uninstall', '--apps', 'kooha,mpv', '--remove-packages')
        command.assert_any_call('sudo', 'pacman', '-R', '--', 'gst-plugins-ugly', 'kooha')
        self.assertNotIn('kooha', (self.home/life.KEYS).read_text())
        (self.home/life.KEYS).write_text('mine')
        run('uninstall')
        self.assertEqual(foot.read_text(), 'original')
        self.assertEqual((self.home/life.KEYS).read_text(), 'mine')
        self.assertFalse((self.home/palette.RECEIPT).exists())

    @patch('scripts.lifecycle.check_session')
    @patch('scripts.lifecycle.enabled', return_value=False)
    @patch('scripts.lifecycle.preference', return_value=None)
    @patch('scripts.lifecycle.command')
    @patch('scripts.lifecycle.installed', return_value=set(install.REQUIRED) | {'quickshell'})
    def test_interrupted_install_and_preferences(self, packages, command, pref, *_):
        layout = self.home/'.config/hypr/monitors.lua'
        layout.parent.mkdir(parents=True)
        layout.write_text('custom')
        with patch('scripts.restore.replace', wraps=restore.replace) as write:
            original = write._mock_wraps
            def interrupt(path, data, mode):
                if path == self.home/life.KEYS:
                    raise RuntimeError('interrupted')
                original(path, data, mode)
            write.side_effect = interrupt
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                life.main(self.home, ['install', '--apply'])
        life.main(self.home, ['install', '--apply'])
        pref.side_effect = lambda key: "'prefer-dark'" if key == 'color-scheme' else "'custom'"
        life.main(self.home, ['uninstall', '--apply'])
        command.assert_any_call('gsettings', 'reset', install.SCHEMA, 'color-scheme')
        self.assertEqual(layout.read_text(), 'custom')
        self.assertFalse((self.home/life.KEYS).exists())
