#!/usr/bin/env python3
"""Non-destructive installer and theme contract tests."""
import configparser
import importlib.util
import json
from pathlib import Path
import tempfile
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
            self.assertFalse(json.loads((backup/'manifest.json').read_text())['.config/gtk-3.0/gtk.css'])
            self.assertFalse(json.loads((backup/'manifest.json').read_text())['.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml'])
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

    def test_greeter_matches_lock_clock_and_falls_back_to_sage(self):
        lock = (ROOT/'config/hypr/hyprlock.conf').read_text()
        greeter = (ROOT/'integration/sddm-minimal-slate/Main.qml').read_text()
        self.assertIn('●  $TIME12', lock)
        self.assertIn('"●  " + Qt.formatTime(root.now, "h:mm AP")', greeter)
        self.assertIn('dynamicColors ? "#" + token : "#add7c7"', greeter)

    def test_palette_and_motion_contract(self):
        config = configparser.ConfigParser(interpolation=None)
        config.read(ROOT/'integration/fuzzel.ini')
        self.assertEqual(config['colors']['background'], '151b21ff')
        self.assertEqual(config['colors']['match'], 'add7c7ff')
        thunar_css = (ROOT/'integration/thunar-gtk.css').read_text()
        self.assertIn('background-color: #151b21', thunar_css)
        self.assertIn('background-color: #263e3c', thunar_css)
        self.assertIn('background-color: #add7c7', thunar_css)
        self.assertIn('.thunar', thunar_css)
        lua = (ROOT/'integration/hyprland-theme.lua').read_text()
        self.assertNotIn('spring =', lua)
        self.assertNotIn('style = "loop"', lua)
        self.assertIn('shadow = { enabled = false }', lua)
        self.assertIn('blur = { enabled = false }', lua)
        self.assertIn('animation = "popin 96%"', lua)
        self.assertIn('style = "slidefade 14%"', lua)
        self.assertEqual(lua, (ROOT/'config/hypr/minimal-theme.lua').read_text())
        self.assertIn('WlrLayershell.namespace: "minimal-popup"', (ROOT/'PopupPanel.qml').read_text())


if __name__ == '__main__':
    unittest.main()
