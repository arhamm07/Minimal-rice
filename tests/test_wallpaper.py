#!/usr/bin/env python3
"""Isolated wallpaper helper tests. No live wallpaper or service changes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import wallpaper


class WallpaperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wallpaper-test-')
        root = Path(self.temp.name)
        self.home = root
        login = patch.object(wallpaper, 'LOGIN', root/'theme.conf.user')
        login.start()
        self.addCleanup(login.stop)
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

    def test_corrupt_install_record_cannot_leave_wallpaper_and_colors_out_of_sync(self):
        old = dict(path=str(self.second), mode='fit')
        record = self.home / wallpaper.palette.RECEIPT
        record.parent.mkdir(parents=True)
        for invalid in ('{', '{}', '{"files": null}'):
            wallpaper.save_state(old)
            record.write_text(invalid)
            with patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'):
                with self.assertRaisesRegex(RuntimeError, 'installation record'):
                    wallpaper.apply(self.first, 'fill', 'sage')
            self.assertEqual(wallpaper.load_state(), old)
            self.assertEqual(record.read_text(), invalid)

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

    def test_file_picker_refresh_only_when_gtk_changes(self):
        from scripts import palette
        css = self.home / '.config/gtk-3.0/gtk.css'
        css.parent.mkdir(parents=True)
        css.write_bytes((palette.CONFIG / 'gtk-3.0/gtk.css').read_bytes())
        with patch('scripts.palette.extract', return_value='9cb8d3'), \
                patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'), \
                patch.object(wallpaper, 'refresh_chooser', return_value='') as refresh:
            wallpaper.apply(self.first, 'fill', 'wallpaper')
            refresh.assert_called_once()
            wallpaper.apply(self.first, 'fit', 'wallpaper')
            refresh.assert_called_once()
            wallpaper.apply(self.first, 'fit', 'sage')
            self.assertEqual(refresh.call_count, 2)

    def test_busy_picker_retries_even_when_palette_is_unchanged(self):
        css = self.home / '.config/gtk-3.0/gtk.css'
        with patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'), \
                patch('scripts.palette.install', side_effect=[{css}, set(), set()]), \
                patch.object(wallpaper, 'refresh_chooser', side_effect=[' Retry.', '']) as refresh:
            result = wallpaper.apply(self.first, 'fit', 'sage')
            self.assertIn('Retry', result['message'])
            self.assertTrue(wallpaper.load_state()['chooser_pending'])
            wallpaper.apply(self.first, 'fit', 'sage')
            self.assertNotIn('chooser_pending', wallpaper.load_state())
            wallpaper.apply(self.first, 'fit', 'sage')
            self.assertEqual(refresh.call_count, 2)

    def test_chooser_skips_open_requests_and_retries(self):
        def result(stdout):
            return subprocess.CompletedProcess([], 0, stdout, '')
        with patch.object(subprocess, 'run', side_effect=[
                result('active'), result('/org/freedesktop/portal/desktop/request/1_2/abc'),
                result('active'), result('/org/freedesktop/portal/desktop/session/1_2/abc'),
                result('[]'), result('')]) as run:
            self.assertIn('Apply', wallpaper.refresh_chooser())
            self.assertEqual(run.call_count, 2)
            self.assertEqual(wallpaper.refresh_chooser(), '')
            self.assertEqual(run.call_args.args[0],
                             ['systemctl', '--user', 'try-restart', 'xdg-desktop-portal-gtk.service'])

    def test_chooser_inactive_or_unavailable(self):
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'inactive\n')) as run:
            self.assertEqual(wallpaper.refresh_chooser(), '')
            run.assert_called_once()
        with patch.object(subprocess, 'run', side_effect=OSError('no bus')):
            self.assertIn('Apply', wallpaper.refresh_chooser())

    def test_only_refresh_mapped_thunar_file_views(self):
        window = dict(mapped=True, hidden=False, floating=False, title='Home - Thunar',
                      address='0x123', **{'class': 'thunar'})
        windows = [window, dict(window, title='Rename', floating=True),
                   dict(window, hidden=True), dict(window, mapped=False),
                   dict(window, title='Preferences'), dict(window, address='not-an-address'),
                   dict(window, **{'class': 'foot'})]
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(
                [], 0, json.dumps(windows))) as run:
            wallpaper.refresh_folders()
            self.assertEqual(run.call_count, 3)
            self.assertEqual(run.call_args_list[1], run.call_args_list[2])
            self.assertEqual(run.call_args.args[0][:2], ['hyprctl', 'dispatch'])
            self.assertIn('address:0x123', run.call_args.args[0][2])

    def test_refresh_only_after_managed_icon_changes(self):
        from scripts import palette
        icon = self.home / palette.ICON_ROOT / '48x48/places/folder.svg'
        with patch.object(subprocess, 'run'), patch.object(wallpaper, 'wait_for_backend'), \
                patch.object(palette, 'install', side_effect=[{icon}, set()]), \
                patch.object(wallpaper, 'refresh_folders') as refresh:
            wallpaper.apply(self.first, 'fit', 'sage')
            wallpaper.apply(self.first, 'fit', 'sage')
            refresh.assert_called_once()

    def test_serve_replaces_python_with_static_backend(self):
        wallpaper.save_state({'path': str(self.first), 'mode': 'fill'})
        with patch.object(wallpaper.os, 'execv') as execute:
            wallpaper.serve()
        self.assertEqual(execute.call_args.args[0], '/usr/bin/swaybg')
        self.assertIn(str(self.first), execute.call_args.args[1])
        self.assertEqual(execute.call_args.args[1][:3], ['swaybg','--output','*'])

    @patch('scripts.palette.extract', return_value='9cb8d3')
    def test_preview_is_read_only(self, extract):
        self.assertEqual(wallpaper.preview(self.first, 'wallpaper')['accent'], '9cb8d3')
        self.assertEqual(wallpaper.preview(self.first, 'sage')['accent'], 'add7c7')
        self.assertFalse(self.state.exists())
        extract.assert_called_once()

    @patch.object(wallpaper, 'wait_for_backend')
    @patch.object(subprocess, 'run', side_effect=lambda args, _run=subprocess.run, **kwargs:
                  _run(args, **kwargs) if args[0] == 'magick' else subprocess.CompletedProcess(args, 0))
    def test_undo_restores_exact_palette_and_fit(self, run, wait):
        from scripts import palette
        palette.write(self.home/palette.LOCK, palette.render('hypr/hyprlock.conf', palette.SAGE))
        image = self.home/'.local/state/minimal-shell/ridgeline.png'
        with patch.object(palette, 'extract', return_value='9cb8d3') as extract:
            wallpaper.apply(self.first, 'fit', 'wallpaper')
            original = image.read_bytes()
            wallpaper.apply(self.second, 'fill', 'sage')
            self.assertNotEqual(image.read_bytes(), original)
            wallpaper.apply(self.second, 'fill', 'sage')
            extract.return_value = 'ffaabc'
            result = wallpaper.undo()
            self.assertEqual(image.read_bytes(), original)
            self.assertEqual((result['path'], result['mode']), (str(self.first), 'fit'))
            self.assertEqual(palette.current(self.home)['accent'], '9cb8d3')
            self.assertFalse(wallpaper.inventory()['canUndo'])
            extract.assert_called_once()

    @patch.object(wallpaper, 'wait_for_backend')
    @patch.object(subprocess, 'run')
    def test_missing_undo_image_preserves_state(self, run, wait):
        wallpaper.apply(self.first, 'fit', 'sage')
        wallpaper.apply(self.second, 'fill', 'sage')
        self.first.unlink()
        before = self.state.read_bytes()
        with self.assertRaises(ValueError):
            wallpaper.undo()
        self.assertEqual(self.state.read_bytes(), before)

    def test_login_file_is_opt_in_and_data_only(self):
        from scripts import palette
        target = self.home/'theme.conf.user'
        wallpaper.sync_login(palette.SAGE, target)
        self.assertFalse(target.exists())
        target.write_text('[General]\nMinimalAccent=sage\n')
        wallpaper.sync_login(palette.dynamic('9cb8d3'), target)
        self.assertEqual(target.read_text(), '[General]\nMinimalAccent=9cb8d3\n')
        custom = '[General]\nBackground=mine\n'
        target.write_text(custom)
        wallpaper.sync_login(palette.SAGE, target)
        self.assertEqual(target.read_text(), custom)

if __name__ == '__main__':
    unittest.main()
