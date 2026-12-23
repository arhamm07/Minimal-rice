#!/usr/bin/env python3
"""Isolated wallpaper helper tests. No live wallpaper or service changes."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HELPER = Path(__file__).resolve().parents[1] / 'scripts/wallpaper.py'
if not HELPER.exists():
    HELPER = Path.home() / '.jcode/scratch/minimal-wallpaper-helper.py'
spec = importlib.util.spec_from_file_location('wallpaper', HELPER)
wallpaper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wallpaper)

class WallpaperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wallpaper-test-', dir=str(Path.home()/'.jcode/scratch'))
        root = Path(self.temp.name)
        self.home = root
        self.home_patch = patch.object(Path, 'home', return_value=root)
        self.home_patch.start()
        self.addCleanup(self.home_patch.stop)
        self.root = root/'wallpapers'
        self.root.mkdir()
        self.state = root/'state/wallpaper.json'
        self.first = self.root/'a space # and apostrophe\'s.png'
        self.first.write_bytes(b'test image filename validation')
        self.second = self.root/'nested/Z.jpg'
        self.second.parent.mkdir()
        self.second.write_bytes(b'test')
        (self.root/'not-an-image.txt').write_text('ignore')
        self.patch_root = patch.object(wallpaper, 'ROOT', self.root)
        self.patch_state = patch.object(wallpaper, 'STATE', self.state)
        self.patch_root.start()
        self.patch_state.start()

    def tearDown(self):
        self.patch_state.stop()
        self.patch_root.stop()
        self.temp.cleanup()

    def test_inventory_is_sorted_and_file_urls_are_encoded(self):
        result = wallpaper.inventory()
        self.assertEqual(len(result['images']), 2)
        self.assertEqual(result['images'][0]['path'], str(self.first))
        self.assertIn('%20', result['images'][0]['url'])
        self.assertIn('%23', result['images'][0]['url'])

    def test_external_and_non_image_paths_rejected(self):
        with self.assertRaises(ValueError):
            wallpaper.validate_image('/etc/passwd')
        with self.assertRaises(ValueError):
            wallpaper.validate_image(self.root/'not-an-image.txt')
        (self.root/'external.png').symlink_to('/etc/passwd')
        self.assertEqual(len(wallpaper.inventory()['images']), 2)

    def test_missing_root_returns_empty(self):
        with patch.object(wallpaper, 'ROOT', self.root/'absent'):
            self.assertEqual(wallpaper.inventory()['images'], [])

    def test_atomic_state_and_apply_uses_argument_vectors(self):
        with patch('scripts.palette.extract', return_value='9cb8d3'), patch.object(subprocess, 'run') as run, patch.object(wallpaper, 'wait_for_backend'):
            result = wallpaper.apply(str(self.first), 'fit')
        self.assertEqual(result['path'], str(self.first))
        self.assertEqual(wallpaper.load_state()['mode'], 'fit')
        self.assertEqual(run.call_args_list[-1].args[0], ['systemctl','--user','restart',wallpaper.UNIT])
        self.assertFalse(self.state.with_suffix('.json.new').exists())

    def test_failed_apply_restores_previous_selection(self):
        wallpaper.save_state({'path': str(self.second), 'mode': 'fill'})
        old = self.state.read_bytes()
        with patch('scripts.palette.extract', return_value='9cb8d3'), patch.object(subprocess, 'run', side_effect=[subprocess.CompletedProcess([], 0), subprocess.CalledProcessError(1, 'systemctl', stderr='denied'), subprocess.CompletedProcess([], 0)]):
            with self.assertRaises(RuntimeError):
                wallpaper.apply(str(self.first), 'fill')
        self.assertEqual(self.state.read_bytes(), old)

    def test_palette_mode_and_fallback(self):
        from scripts import palette
        with patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'), \
                patch.object(palette, 'extract', return_value='9cb8d3') as sample:
            wallpaper.apply(self.first, 'fill', 'wallpaper')
            self.assertEqual(palette.current(self.home)['accent'], '9cb8d3')
            wallpaper.apply(self.first, 'fit', 'sage')
            self.assertEqual(wallpaper.inventory()['theme'], 'sage')
            self.assertEqual(palette.current(self.home), palette.SAGE)
            sample.assert_called_once()
            sample.return_value = None
            result = wallpaper.apply(self.first, 'fill', 'wallpaper')
            self.assertIn('Sage', result['message'])
            self.assertEqual(palette.current(self.home), palette.SAGE)

    def test_theme_failure_rolls_back_wallpaper(self):
        old = dict(path=str(self.second), mode='fit')
        wallpaper.save_state(old)
        with patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'), \
                patch('scripts.palette.install', side_effect=OSError('full')):
            with self.assertRaises(RuntimeError):
                wallpaper.apply(self.first, 'fill', 'sage')
        self.assertEqual(wallpaper.load_state(), old)

    def test_serve_replaces_python_with_static_backend(self):
        wallpaper.save_state({'path': str(self.first), 'mode': 'fill'})
        with patch.object(wallpaper.os, 'execv') as execute:
            wallpaper.serve()
        self.assertEqual(execute.call_args.args[0], '/usr/bin/swaybg')
        self.assertIn(str(self.first), execute.call_args.args[1])
        self.assertEqual(execute.call_args.args[1][:3], ['swaybg','--output','*'])

if __name__ == '__main__':
    unittest.main()
