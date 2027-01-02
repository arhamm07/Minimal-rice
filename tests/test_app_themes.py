#!/usr/bin/env python3
"""Non-destructive installer and theme contract tests."""
import configparser
import importlib.util
import json
import os
import shutil
import subprocess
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

    def test_lock_uses_plain_twelve_hour_clock(self):
        lock = (ROOT/'config/hypr/hyprlock.conf').read_text()
        self.assertIn('$TIME12', lock)
        self.assertNotIn('●', lock)

    @unittest.skipUnless(shutil.which('qml6'), 'requires Qt Quick')
    def test_greeter_clock_and_accent_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'theme').symlink_to(ROOT/'integration/sddm-minimal-slate')
            preview = Path(tmp)/'Preview.qml'
            preview.write_text("""
import QtQuick
import "theme"
Window {
    visible: true
    width: 1536
    height: 864
    property var config: ({stringValue: key => key === "MinimalAccent" ? token : ""})
    property string token: "invalid"
    property var userModel: ({lastUser: "demo"})
    property var keyboard: ({capsLock: false})
    ListModel { id: sessionModel; property int lastIndex: 0; ListElement { name: "Hyprland" } }
    QtObject {
        id: sddm
        property bool canReboot: true
        property bool canPowerOff: true
        signal loginFailed()
        signal loginSucceeded()
        signal informationMessage(string message)
    }
    Main { id: screenItem; anchors.fill: parent; now: new Date(2027, 0, 2, 22, 24) }
    function labels(item) {
        if (item instanceof Image && item.visible && item.status === Image.Ready)
            return ['ready ' + item.source.toString()]
        const visible = item.visible && item.text ? [item.text] : []
        return visible.concat(...item.children.map(child => labels(child)))
    }
    Component.onCompleted: {
        sddm.loginFailed()
        console.log(JSON.stringify(labels(screenItem)))
        console.log(screenItem.color, screenItem.accent)
        token = "d3b69c"
        console.log(screenItem.accent)
        Qt.callLater(Qt.quit)
    }
}
""")
            result = subprocess.run(['qml6', str(preview)], capture_output=True, text=True,
                                    env=dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_QPA_PLATFORMTHEME='',
                                             QT_FORCE_STDERR_LOGGING='1', LC_ALL='C.UTF-8', QT_QUICK_BACKEND='software'),
                                    timeout=10)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 0, output)
            self.assertRegex(output, r'ready [^"]*ridgeline\.png')
            for label in ('Saturday, 2 January', 'demo', 'Login failed', 'Hyprland', 'Restart', 'Shut down'):
                self.assertIn(label, output)
            self.assertIn('"10:24"', output)
            self.assertIn('"PM"', output)
            self.assertNotIn('●', output)
            self.assertIn('#000000 #add7c7', output)
            self.assertIn('#d3b69c', output)
            self.assertNotIn('Error:', output)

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
