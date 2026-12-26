"""All compositor, selector, capture and clipboard commands are mocked."""
import base64
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('screenshot', Path(__file__).resolve().parents[1] / 'scripts/screenshot.py')
screenshot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(screenshot)
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0WQAAAAASUVORK5CYII=')


class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'Pictures' / 'Screenshots'
        self.root_patch = patch.object(screenshot, 'ROOT', self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        preview = patch.object(screenshot, 'preview', side_effect=lambda image, name: screenshot.save(image, name))
        self.preview = preview.start()
        self.addCleanup(preview.stop)
        self.commands = []
        self.window = {'address': '0x1234', 'mapped': True, 'hidden': False,
                       'at': [-1920, 20], 'size': [800, 600]}
        self.monitors = [{'name': 'DP-1', 'focused': False},
                         {'name': 'DP-2', 'focused': True, 'scale': 1.5, 'transform': 1}]
        self.selection = '-10,20 300x200\n'
        self.select_code = 0
        self.capture_error = None
        self.clipboard_error = None
        self.capture_bytes = PNG
        self.copied = None
        self.launch = patch.object(subprocess, 'Popen')
        self.popen = self.launch.start()
        self.addCleanup(self.launch.stop)
        self.popen.return_value.communicate.return_value = ('', None)
        # Patch every subprocess globally within the helper so tests cannot capture a screen.
        self.run_patch = patch.object(screenshot.subprocess, 'run', side_effect=self.run_command)
        self.run_patch.start()
        self.addCleanup(self.run_patch.stop)

    def run_command(self, args, **kwargs):
        self.assertIsInstance(args, list)
        self.assertNotIn('shell', kwargs)
        self.commands.append(args)
        if args[0] == 'hyprctl':
            self.assertEqual(args[1], '-j')
            data = self.window if args[2] == 'activewindow' else self.monitors
            return subprocess.CompletedProcess(args, 0, json.dumps(data), '')
        if args[0] == 'slurp':
            return subprocess.CompletedProcess(args, self.select_code, self.selection, '')
        if args[0] == 'grim':
            os.write(kwargs['stdout'].fileno(), self.capture_bytes)
            if self.capture_error:
                raise self.capture_error
            return subprocess.CompletedProcess(args, 0, None, b'')
        if args[0] == 'wl-copy':
            self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
            if self.clipboard_error:
                raise self.clipboard_error
            # Read raw fd just like a child process, detecting buffered-offset bugs.
            self.copied = os.read(kwargs['stdin'].fileno(), 100000)
            return subprocess.CompletedProcess(args, 0, None, b'')
        if args[0] == 'notify-send':
            return subprocess.CompletedProcess(args, 0, None, '')
        self.fail(f'Unexpected command: {args}')

    def cli(self, mode, *flags):
        output = io.StringIO()
        with redirect_stdout(output):
            code = screenshot.main([mode, *flags])
        return code, json.loads(output.getvalue())

    def test_preview_cancel_discards_everything(self):
        self.preview.side_effect = screenshot.Cancelled()
        for mode in ('region', 'window', 'display'):
            self.assertEqual(self.cli(mode, '--notify'), (0, {'status': 'cancelled', 'copied': False}))
            self.assertFalse(self.root.exists())
        self.assertIsNone(self.copied)
        self.popen.assert_not_called()
        self.assertNotIn('notify-send', [args[0] for args in self.commands])

    def test_rename_before_save(self):
        def rename(image, name):
            self.assertFalse(self.root.exists())
            self.assertIsNone(self.copied)
            return screenshot.save(image, "Project's UI.png")
        self.preview.side_effect = rename
        _, result = self.cli('window')
        self.assertEqual(Path(result['path']), self.root/"Project's UI.png")
        self.assertEqual(self.copied, PNG)

    def test_edits_are_flattened_before_save_and_copy(self):
        import cairo
        original = cairo.ImageSurface(cairo.FORMAT_ARGB32, 40, 30)
        ctx = cairo.Context(original)
        ctx.set_source_rgb(1, 1, 1)
        ctx.paint()
        buffer = io.BytesIO()
        original.write_to_png(buffer)
        self.capture_bytes = buffer.getvalue() + b'private metadata'

        def edit(image, name):
            editor = screenshot.Editor(image)
            editor.apply('Crop', [(35, 25), (5, 5)])
            editor.apply('Highlight', [(0, 0), (20, 10)])
            editor.apply('Redact', [(10.2, 2.3), (19.1, 8.1)])
            editor.apply('Annotate', [(1, 15), (10, 15), (20, 15)])
            editor.apply('Crop', [(0, 0), (1, 1)])
            self.root.mkdir(parents=True)
            (self.root / 'taken.png').write_bytes(b'unchanged')
            with self.assertRaises(FileExistsError):
                editor.save('taken.png')
            self.assertEqual((self.root / 'taken.png').read_bytes(), b'unchanged')
            editor.undo()
            return editor.save(name)

        self.preview.side_effect = edit
        code, result = self.cli('display')
        self.assertEqual(code, 0)
        self.assertEqual(self.copied, Path(result['path']).read_bytes())
        self.assertNotIn(b'private metadata', self.copied)
        output = cairo.ImageSurface.create_from_png(io.BytesIO(self.copied))
        self.assertEqual((output.get_width(), output.get_height()), (30, 20))

        def pixel(x, y):
            offset = y * output.get_stride() + 4 * x
            return int.from_bytes(output.get_data()[offset:offset+4], 'little')

        for y in range(2, 9):
            for x in range(10, 20):
                self.assertEqual(pixel(x, y), 0xff000000)
        self.assertEqual(pixel(29, 19), 0xffffffff)
        self.assertTrue(0 < pixel(4, 4) & 255 < 255)
        self.assertNotEqual(pixel(9, 15), 0xffffffff)

    def test_unsafe_names(self):
        for name in ('  ', '.png', '..', '../outside', '/absolute.png', 'x\ny', 'a'*256):
            with self.subTest(name=name), self.assertRaises(ValueError):
                screenshot.png_name(name)

    def test_notification_starts_before_copy(self):
        with patch.object(screenshot, 'start_notification', side_effect=lambda path: self.commands.append(['started'])):
            self.cli('display', '--notify')
        names = [args[0] for args in self.commands]
        self.assertLess(names.index('started'), names.index('wl-copy'))

    def test_notification_opens_only_saved_path(self):
        self.popen.return_value.communicate.return_value = ('open\n', None)
        code, result = self.cli('region', '--notify')
        self.assertEqual(code, 0)
        notice = self.popen.call_args_list[0].args[0]
        self.assertIn('open=Open', notice)
        self.assertIn(Path(result['path']).name, notice[-1])
        self.assertEqual(self.popen.call_args.args[0], ['xdg-open', result['path']])

    def test_notification_failure_does_not_change_save(self):
        self.popen.return_value.communicate.side_effect = subprocess.TimeoutExpired('notify-send', 8)
        code, result = self.cli('display', '--notify')
        self.popen.return_value.kill.assert_called_once()
        self.assertEqual(code, 0)
        self.assertTrue(Path(result['path']).is_file())
        self.popen.side_effect = FileNotFoundError()
        self.assertEqual(self.cli('display', '--notify')[0], 0)

    def test_notify_cancel_and_partial_failure(self):
        self.select_code = 1
        self.cli('region', '--notify')
        self.assertEqual(len(self.commands), 1)
        self.clipboard_error = OSError()
        self.assertEqual(self.cli('window', '--notify')[0], 1)
        self.assertIn('clipboard', self.commands[-1][-2])
        self.capture_error = OSError()
        self.assertEqual(self.cli('window', '--notify')[0], 1)
        self.assertIn('Screenshot failed', self.commands[-1])
        self.assertNotIn('open=Open', self.commands[-1])

    def test_region_saves_png_and_copies_exact_bytes(self):
        code, result = self.cli('region')
        self.assertEqual(code, 0)
        self.assertEqual(result['status'], 'saved')
        self.assertTrue(result['copied'])
        self.assertEqual(Path(result['path']).read_bytes(), PNG)
        self.assertEqual(self.copied, PNG)
        self.assertIn(['grim', '-t', 'png', '-l', '1', '-g', '-10,20 300x200', '-'], self.commands)
        self.assertIn(['wl-copy', '--type', 'image/png'], self.commands)
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(Path(result['path']).stat().st_mode), 0o600)

    def test_window_uses_logical_negative_coordinates(self):
        self.assertEqual(self.cli('window')[0], 0)
        self.assertIn(['grim', '-t', 'png', '-l', '1', '-g', '-1920,20 800x600', '-'], self.commands)
        self.assertNotIn('slurp', [args[0] for args in self.commands])

    def test_focused_display_delegates_scale_and_transform_to_grim(self):
        for mode in ('display', 'focused-display'):
            with self.subTest(mode=mode):
                self.assertEqual(self.cli(mode)[0], 0)
                self.assertIn(['grim', '-t', 'png', '-l', '1', '-o', 'DP-2', '-'], self.commands)

    def test_cancel_does_not_create_files_or_copy(self):
        for code, selection in ((1, ''), (0, '')):
            self.select_code, self.selection = code, selection
            self.assertEqual(self.cli('region'), (0, {'status': 'cancelled', 'copied': False}))
            self.assertFalse(self.root.exists())
        self.assertEqual([args[0] for args in self.commands], ['slurp', 'slurp'])

    def test_invalid_geometry_never_captures(self):
        for selection in ('0,0 0x40', '0,0 20x0', '0,0 1x1; touch /bad', 'garbage'):
            with self.subTest(selection=selection):
                self.selection = selection
                self.assertEqual(self.cli('region')[0], 1)
        self.assertFalse(self.root.exists())
        self.assertTrue(all(args[0] == 'slurp' for args in self.commands))

    def test_no_active_window_or_bad_geometry_never_captures(self):
        for window in ({}, [], {'mapped': False}, {'hidden': True},
                       {'at': [0, 0], 'size': [-1, 20]},
                       {'at': [0.5, 0], 'size': [20, 20]},
                       {'at': [True, 0], 'size': [20, 20]},
                       {'at': [0], 'size': [20, 20]}):
            with self.subTest(window=window):
                self.window = window
                self.assertEqual(self.cli('window')[0], 1)
        self.assertFalse(self.root.exists())

    def test_no_focused_monitor_or_bad_json_shape_never_captures(self):
        for monitors in ({}, [], [{'focused': True}], [{'name': 'DP-1', 'focused': False}],
                         [{'name': 'DP-1', 'focused': True, 'disabled': True}],
                         [{'name': 'A', 'focused': True}, {'name': 'B', 'focused': True}]):
            with self.subTest(monitors=monitors):
                self.monitors = monitors
                self.assertEqual(self.cli('display')[0], 1)
        self.assertFalse(self.root.exists())

    def test_command_arguments_not_shell_interpolated(self):
        self.monitors = [{'name': 'DP-1; $(touch /bad)', 'focused': True}]
        self.assertEqual(self.cli('display')[0], 0)
        self.assertIn(['grim', '-t', 'png', '-l', '1', '-o', 'DP-1; $(touch /bad)', '-'], self.commands)

    def test_capture_failure_removes_partial_file(self):
        for error in (subprocess.CalledProcessError(1, ['grim']),
                      subprocess.TimeoutExpired(['grim'], 30), FileNotFoundError('grim')):
            with self.subTest(error=error):
                self.capture_error = error
                self.assertEqual(self.cli('display')[0], 1)
                self.assertFalse(self.root.exists())
        self.assertIsNone(self.copied)

    def test_invalid_png_removed(self):
        self.capture_bytes = b'not a png'
        self.assertEqual(self.cli('window')[0], 1)
        self.assertFalse(self.root.exists())
        self.assertIsNone(self.copied)

    def test_clipboard_failure_preserves_saved_image(self):
        for error in (FileNotFoundError('wl-copy'), subprocess.CalledProcessError(1, ['wl-copy']),
                      subprocess.TimeoutExpired(['wl-copy'], 10)):
            with self.subTest(error=error):
                self.clipboard_error = error
                code, result = self.cli('display')
                self.assertEqual(code, 1)
                self.assertEqual(result['status'], 'saved')
                self.assertFalse(result['copied'])
                self.assertEqual(Path(result['path']).read_bytes(), PNG)

    def test_exclusive_collision_does_not_overwrite(self):
        with patch.object(screenshot.secrets, 'token_hex', return_value='fixed'), \
                patch.object(screenshot, 'datetime') as clock:
            clock.now.return_value = __import__('datetime').datetime(2026, 1, 1)
            code, result = self.cli('display')
            self.assertEqual(code, 0)
            path = Path(result['path'])
            path.write_bytes(b'keep me')
            self.assertEqual(self.cli('display')[0], 1)
            self.assertEqual(path.read_bytes(), b'keep me')

    def test_symlink_directory_rejected(self):
        self.root.parent.mkdir(parents=True)
        target = Path(self.temp.name) / 'elsewhere'
        target.mkdir()
        self.root.symlink_to(target, target_is_directory=True)
        self.assertEqual(self.cli('display')[0], 1)
        self.assertEqual(list(target.iterdir()), [])
        self.assertIsNone(self.copied)

    def test_keyboard_interrupt_cleans_partial_capture(self):
        self.capture_error = KeyboardInterrupt()
        self.assertEqual(self.cli('display')[1]['status'], 'cancelled')
        self.assertFalse(self.root.exists())

    def test_existing_directory_permissions_are_private(self):
        self.root.mkdir(parents=True, mode=0o755)
        self.assertEqual(self.cli('display')[0], 0)
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o700)

    def test_selector_error_does_not_create_files(self):
        self.select_code = 2
        self.assertEqual(self.cli('region')[0], 1)
        self.assertFalse(self.root.exists())
        self.assertIsNone(self.copied)

    def test_symlink_filename_cannot_overwrite_target(self):
        self.root.mkdir(parents=True)
        target = Path(self.temp.name) / 'untouched'
        target.write_bytes(b'keep me')
        name = self.root / 'Screenshot-20260101-000000-fixed.png'
        name.symlink_to(target)
        with patch.object(screenshot.secrets, 'token_hex', return_value='fixed'), \
                patch.object(screenshot, 'datetime') as clock:
            clock.now.return_value = __import__('datetime').datetime(2026, 1, 1)
            self.assertEqual(self.cli('display')[0], 1)
        self.assertEqual(target.read_bytes(), b'keep me')
        self.assertTrue(name.is_symlink())
        self.assertIsNone(self.copied)

    def test_invalid_json_or_missing_hyprctl_report_error(self):
        for error in (json.JSONDecodeError('bad JSON', '', 0), FileNotFoundError('hyprctl')):
            with patch.object(screenshot, 'hypr_json', side_effect=error):
                self.assertEqual(self.cli('window')[0], 1)
        self.assertFalse(self.root.exists())


if __name__ == '__main__':
    unittest.main()
