#!/usr/bin/env python3
"""Non-destructive installer and theme contract tests."""
import configparser
import importlib.util
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('app_themes', ROOT/'integration/apply-app-themes.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class AppThemeTests(unittest.TestCase):
    def test_install_preserves_unrelated_and_backs_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            hypr = home/'.config/hypr/hyprland.lua'
            hypr.parent.mkdir(parents=True)
            before = 'monitor_mapping_and_cursor\n' + installer.START + '\nstock_appearance\n' + installer.END + '\nall_keybindings\n'
            hypr.write_text(before)
            fuzzel = home/'.config/fuzzel/fuzzel.ini'
            fuzzel.parent.mkdir()
            fuzzel.write_text('prior_launcher_settings')
            backup = installer.apply(home)
            after = hypr.read_text()
            self.assertTrue(after.startswith('monitor_mapping_and_cursor\n'))
            self.assertTrue(after.endswith(installer.END + '\nall_keybindings\n'))
            self.assertEqual(after.count(installer.INCLUDE), 1)
            self.assertEqual((backup/'.config/hypr/hyprland.lua').read_text(), before)
            self.assertEqual((backup/'.config/fuzzel/fuzzel.ini').read_text(), 'prior_launcher_settings')
            self.assertFalse(json.loads((backup/'manifest.json').read_text())['.config/yazi/theme.toml'])
            installer.apply(home)
            self.assertEqual(hypr.read_text(), after)

    def test_unknown_config_aborts_before_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            hypr = home/'.config/hypr/hyprland.lua'
            hypr.parent.mkdir(parents=True)
            hypr.write_text('custom_layout')
            with self.assertRaises(RuntimeError):
                installer.apply(home)
            self.assertEqual(hypr.read_text(), 'custom_layout')
            self.assertFalse((home/'.config/fuzzel').exists())
            self.assertFalse(list(home.glob('minimal-app-theme-backup-*')))

    def test_palette_and_motion_contract(self):
        config = configparser.ConfigParser(interpolation=None)
        config.read(ROOT/'integration/fuzzel.ini')
        self.assertEqual(config['colors']['background'], '151b21ff')
        self.assertEqual(config['colors']['match'], 'add7c7ff')
        theme = tomllib.loads((ROOT/'integration/yazi-theme.toml').read_text())
        self.assertEqual(theme['app']['overall']['bg'], '#151b21')
        self.assertEqual(theme['indicator']['current']['bg'], '#263e3c')
        self.assertIn('mgr', theme)
        self.assertNotIn('manager', theme)
        lua = (ROOT/'integration/hyprland-theme.lua').read_text()
        self.assertNotIn('spring =', lua)
        self.assertNotIn('style = "loop"', lua)
        self.assertIn('shadow = { enabled = false }', lua)
        self.assertIn('blur = { enabled = false }', lua)
        self.assertIn('popin 98%', lua)


if __name__ == '__main__':
    unittest.main()
