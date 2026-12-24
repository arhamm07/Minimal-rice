import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from scripts import install, restore

ACTIONS = '.config/Thunar/uca.xml'
HELPER = '.local/bin/thunar-extract-zip'


class ZipInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)/"Test user's home"
        self.home.mkdir()

    def test_install_preview_repeat_and_undo(self):
        files = install.zip_files(self.home)
        self.assertIn('zip', install.REQUIRED)
        self.assertEqual(set(files), {ACTIONS, HELPER})
        self.assertEqual(list(self.home.iterdir()), [])
        backup = restore.apply_files(self.home, files, True)
        self.assertTrue(os.access(self.home/HELPER, os.X_OK))
        self.assertIsNone(restore.apply_files(self.home, install.zip_files(self.home), True))
        commands = {a.findtext('name'):a.findtext('command') for a in ET.parse(self.home/ACTIONS).getroot()}
        self.assertEqual(set(commands), {'Extract Here','Compress to ZIP'})
        folder = self.home/"-test's files"
        folder.mkdir()
        (folder/'text').write_text('first')
        args = shlex.split(commands['Compress to ZIP'])
        self.assertEqual(args[-2:], ['%d', '%n'])
        subprocess.run(args[:-2]+[self.home, folder.name], check=True, stdout=subprocess.DEVNULL)
        archive = folder.with_suffix('.zip')
        self.assertTrue(archive.is_file())
        args = shlex.split(commands['Extract Here'])
        self.assertEqual(args[-1], '%F')
        subprocess.run(args[:-1]+[archive], env=dict(os.environ, HOME=str(self.home)), check=True)
        self.assertFalse((folder/folder.name/'text').exists())
        self.assertEqual((self.home/(folder.name+' (2)')/folder.name/'text').read_text(), 'first')
        original = archive.read_bytes()
        (folder/'text').write_text('second')
        subprocess.run(shlex.split(commands['Compress to ZIP'])[:-2]+[self.home, folder.name],
                       check=True, stdout=subprocess.DEVNULL)
        self.assertEqual(archive.read_bytes(), original)
        with ZipFile(self.home/(folder.name+' (2).zip')) as fresh:
            self.assertEqual(fresh.read(folder.name+'/text'), b'second')
        restore.undo(self.home, backup)
        self.assertFalse((self.home/HELPER).exists())
        self.assertFalse((self.home/ACTIONS).exists())

    def test_merge_existing_custom_actions_and_rollback(self):
        xml = self.home/ACTIONS
        xml.parent.mkdir(parents=True)
        original = b'<actions><!--keep--><action><name>Compress to ZIP</name><command>custom</command></action><action><name>Personal</name></action></actions>'
        xml.write_bytes(original)
        files = install.zip_files(self.home)
        self.assertIn(b'<!--keep-->', files[ACTIONS])
        self.assertIn(b'custom', files[ACTIONS])
        self.assertEqual(files[ACTIONS].count(b'Compress to ZIP'), 1)
        self.assertIn(b'Personal', files[ACTIONS])
        backup = restore.apply_files(self.home, files, True)
        restore.undo(self.home, backup)
        self.assertEqual(xml.read_bytes(), original)

    def test_malformed_or_linked_actions_block_install(self):
        xml = self.home/ACTIONS
        xml.parent.mkdir(parents=True)
        xml.write_text('<actions>')
        with self.assertRaises(ValueError):
            install.zip_files(self.home)
        xml.rename(self.home/'other')
        xml.symlink_to(self.home/'other')
        with self.assertRaises(ValueError):
            install.zip_files(self.home)

    def test_custom_id_is_preserved(self):
        xml = self.home/ACTIONS
        xml.parent.mkdir(parents=True)
        xml.write_text('<actions><action><unique-id>1797500000000000-1</unique-id><name>My unzip</name></action></actions>')
        files = install.zip_files(self.home)
        self.assertNotIn(b'Extract Here', files[ACTIONS])
        self.assertIn(b'My unzip', files[ACTIONS])

    @patch('scripts.install.cursor', return_value='Adwaita')
    def test_custom_commands_survive_cursor_fallback(self, _):
        xml = self.home/ACTIONS
        xml.parent.mkdir(parents=True)
        xml.write_text('<actions><action><name>Extract Here</name><command>Bibata-Modern-Ice</command></action></actions>')
        helper = self.home/HELPER
        helper.parent.mkdir(parents=True)
        helper.write_text('my own extractor')
        files = install.profile(self.home)
        self.assertIn(b'Bibata-Modern-Ice', files[ACTIONS])
        self.assertNotIn(HELPER, files)
