#!/usr/bin/env python3
"""Exercise appearance reapplication against a temporary HOME, never real settings."""
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

PROJECT=Path(__file__).resolve().parents[1]

class AppearanceTest(unittest.TestCase):
    def test_preserves_unrelated_settings_and_backs_up_each_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            home=Path(temporary)
            integration=home/'.config/quickshell/minimal/integration'
            integration.mkdir(parents=True)
            for filename in ['hyprlock.conf','fastfetch.jsonc']:
                shutil.copyfile(PROJECT/'integration'/filename,integration/filename)
            uwsm=home/'.config/uwsm/env';uwsm.parent.mkdir(parents=True)
            uwsm.write_text('export UNRELATED=preserved\n')
            gtk=home/'.config/gtk-3.0/settings.ini';gtk.parent.mkdir(parents=True)
            gtk.write_text('[Settings]\ngtk-theme-name=Old\nunrelated=preserved\n')
            system_css=home/'packaged-theme.css'
            system_css.write_text('original system theme')
            gtk4=home/'.config/gtk-4.0/gtk.css'
            gtk4.parent.mkdir()
            gtk4.symlink_to(system_css)
            cursor=home/'.icons/default/index.theme';cursor.parent.mkdir(parents=True)
            cursor.write_text('[Icon Theme]\nInherits=Old\n')
            with patch.object(Path,'home',return_value=home),patch.object(subprocess,'check_output',return_value='[saved-dconf]\n'),patch.object(subprocess,'run') as run:
                run.return_value.stdout = b""
                for _ in range(2):runpy.run_path(str(PROJECT/'integration/apply-appearance.py'),run_name='__main__')
            self.assertEqual(system_css.read_text(),'original system theme')
            self.assertIn('--accent-bg-color: #add7c7',gtk4.read_text())
            for version in ['qt5ct','qt6ct']:
                qt=home/'.config'/version
                palette=qt/'colors/minimal-slate.conf'
                self.assertIn(str(palette),(qt/(version+'.conf')).read_text())
                self.assertIn('#ffadd7c7',palette.read_text())
            self.assertIn('unrelated=preserved',gtk.read_text())
            self.assertIn('gtk-theme-name=Breeze-Dark',gtk.read_text())
            self.assertEqual(uwsm.read_text().count('# BEGIN MINIMAL APPEARANCE'),1)
            self.assertIn('export UNRELATED=preserved',uwsm.read_text())
            backups=sorted(home.glob('minimal-appearance-backup-*'))
            self.assertEqual(len(backups),2)
            self.assertIn('gtk-theme-name=Old',(backups[0]/'.config/gtk-3.0/settings.ini').read_text())
            self.assertIn('Inherits=Old',(backups[0]/'.icons/default/index.theme').read_text())
            self.assertEqual((home/'.config/hypr/hyprlock.conf').read_bytes(),(integration/'hyprlock.conf').read_bytes())
            self.assertTrue(any(call.args[0][0]=='magick' for call in run.call_args_list))
            self.assertTrue(any(call.args[0][0]=='gsettings' for call in run.call_args_list))
            self.assertFalse(any('pkexec' in call.args[0] for call in run.call_args_list))

if __name__=='__main__':unittest.main()
