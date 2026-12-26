#!/usr/bin/env python3
"""Isolated clipboard tests: no live clipboard reads, writes, or service changes."""
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

HELPER = Path(__file__).resolve().parents[1] / 'scripts/clipboard.py'
spec = importlib.util.spec_from_file_location('clipboard', HELPER)
clipboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clipboard)


def result(data):
    return subprocess.CompletedProcess([], 0, stdout=data)


class ClipboardTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(os.environ.get('JCODE_SCRATCH_DIR', Path.home() / '.jcode/scratch'))
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='clipboard-test-', dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = patch.dict(os.environ, {'XDG_RUNTIME_DIR': str(self.root), 'CLIPBOARD_STATE': 'data'})
        self.env.start()
        self.addCleanup(self.env.stop)
        # Default every subprocess to a mock, preventing accidental clipboard IO.
        self.process = patch.object(clipboard.subprocess, 'run')
        self.mock_run = self.process.start()
        self.addCleanup(self.process.stop)
        self.mock_run.side_effect = AssertionError('Unexpected subprocess')

    def metadata(self, klass='foot', initial='foot', types=b'text/plain\n'):
        self.mock_run.side_effect = [result(types), result(json.dumps(
            {'class': klass, 'initialClass': initial}).encode())]

    def test_sensitive_and_unknown_states_never_read_stdin(self):
        for state in ('sensitive', 'nil', 'clear', '', 'future-state'):
            with self.subTest(state=state), patch.dict(os.environ, {'CLIPBOARD_STATE': state}):
                stream = Mock()
                clipboard.store(stream)
                stream.read.assert_not_called()
        self.mock_run.assert_not_called()

    def test_missing_state_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(clipboard.safe_source())
        self.mock_run.assert_not_called()

    def test_kde_hint_rejected_even_with_data_state(self):
        self.mock_run.side_effect = [result(b'text/plain\nx-kde-passwordManagerHint\n')]
        stream = Mock()
        clipboard.store(stream)
        stream.read.assert_not_called()
        self.assertEqual(self.mock_run.call_count, 1)

    def test_password_manager_classes_rejected_case_insensitively(self):
        for klass in ('org.keepassxc.KeePassXC', 'Bitwarden', '1Password', 'proton-pass', 'org.kde.kwalletmanager'):
            with self.subTest(klass=klass):
                self.metadata(klass=klass)
                self.assertFalse(clipboard.safe_source())
        self.metadata(initial='org.keepassxc.KeePassXC')
        self.assertFalse(clipboard.safe_source())

    def test_normal_source_allowed_unknown_focus_rejected(self):
        self.metadata()
        self.assertTrue(clipboard.safe_source())
        self.metadata(klass='', initial='')
        self.assertFalse(clipboard.safe_source())
        self.mock_run.side_effect = [result(b'application/octet-stream\n')]
        self.assertFalse(clipboard.safe_source())

    def test_metadata_failures_are_closed(self):
        for error in (OSError('missing'), subprocess.TimeoutExpired('metadata', 5)):
            self.mock_run.side_effect = error
            self.assertFalse(clipboard.safe_source())
        for data in (b'not json', b'null', b'[]'):
            self.mock_run.side_effect = [result(b'text/plain\n'), result(data)]
            self.assertFalse(clipboard.safe_source())

    def test_store_is_bounded_utf8_text_only(self):
        with patch.object(clipboard, 'safe_source', return_value={clipboard.TEXT}), patch.object(clipboard, 'cliphist') as history:
            for data in (b'', b'\xff', b'abc\x00def', b'x' * (clipboard.MAX_ENTRY_BYTES + 1)):
                clipboard.store(io.BytesIO(data))
            history.assert_not_called()
            clipboard.store(io.BytesIO(b'synthetic text\n'))
            history.assert_called_once_with(self.root / 'minimal-clipboard', 'store', b'synthetic text\n')

    def test_focus_change_before_store_is_rejected(self):
        with patch.object(clipboard, 'safe_source', side_effect=[{clipboard.TEXT}, set()]), patch.object(clipboard, 'cliphist') as history:
            clipboard.store(io.BytesIO(b'synthetic text'))
            history.assert_not_called()

    def test_runtime_private_no_persistent_fallback(self):
        directory = clipboard.runtime_dir()
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        with clipboard.locked(directory):
            self.assertEqual(stat.S_IMODE((directory / 'lock').stat().st_mode), 0o600)
        for value in ('', 'relative'):
            with patch.dict(os.environ, {'XDG_RUNTIME_DIR': value}), self.assertRaises(RuntimeError):
                clipboard.runtime_dir()
        self.root.chmod(0o755)
        with self.assertRaises(RuntimeError):
            clipboard.runtime_dir()
        self.root.chmod(0o700)

    def test_runtime_symlinks_rejected(self):
        target = self.root / 'target'
        target.mkdir(mode=0o700)
        (self.root / 'minimal-clipboard').symlink_to(target)
        with self.assertRaises(RuntimeError):
            clipboard.runtime_dir()

    def test_database_size_and_symlink_guard(self):
        directory = clipboard.runtime_dir()
        db = directory / 'db'
        with db.open('wb') as stream:
            stream.truncate(clipboard.MAX_DB_BYTES + 1)
        with clipboard.locked(directory):
            self.assertFalse(db.exists())
        db.symlink_to(self.root / 'unrelated')
        with self.assertRaises(RuntimeError):
            with clipboard.locked(directory):
                pass

    def test_clear_needs_explicit_confirmation_and_never_clears_clipboard(self):
        db = clipboard.runtime_dir() / 'db'
        db.write_bytes(b'synthetic database')
        clipboard.clear(False)
        self.assertTrue(db.exists())
        clipboard.clear(True)
        self.assertFalse(db.exists())
        self.mock_run.assert_not_called()

    def test_list_copy_delete_use_opaque_tokens(self):
        directory = clipboard.runtime_dir()
        (directory / 'db').touch()
        entries = b'2\tsecond\n1\tfirst\n'
        with patch.object(clipboard, 'cliphist', side_effect=[entries, entries, b'first', entries, b'']) as history:
            rows = clipboard.list_entries()
            self.assertEqual([r['label'] for r in rows], ['second', 'first'])
            self.assertNotIn('first', rows[1]['token'])
            self.mock_run.side_effect = [result(b'')]
            clipboard.select('copy', rows[1]['token'])
            clipboard.select('delete', rows[0]['token'])
        self.assertEqual(history.call_args.args, (directory, 'delete', b'2\tsecond'))
        self.mock_run.assert_called_once()
        self.assertEqual(self.mock_run.call_args.args[0], ['wl-copy', '--type', 'text/plain;charset=utf-8'])
        self.assertEqual(self.mock_run.call_args.kwargs['input'], b'first')

    def test_empty_and_stale_entries(self):
        self.assertEqual(clipboard.list_entries(), [])
        db = clipboard.runtime_dir() / 'db'
        db.touch()
        with patch.object(clipboard, 'cliphist', side_effect=[b'1\told', b'1\tnew', b'1\tnew']):
            token = clipboard.list_entries()[0]['token']
            for operation in ('copy', 'delete'):
                with self.assertRaises(RuntimeError):
                    clipboard.select(operation, token)
        self.mock_run.assert_not_called()

    def test_images_require_matching_metadata_before_and_after_delivery(self):
        image = b'\x89PNG\r\n\x1a\nsynthetic'
        for data, types in [(image, b'image/jpeg'), (image, b'text/plain'), (b'fake', b'image/png'),
                            (image + bytes(clipboard.MAX_IMAGE_BYTES), b'image/png')]:
            self.metadata(types=types)
            with patch.object(clipboard, 'cliphist') as history:
                clipboard.store(io.BytesIO(data))
                history.assert_not_called()
        with patch.object(clipboard, 'safe_source', side_effect=[{'image/png'}, {'image/jpeg'}]), patch.object(clipboard, 'cliphist') as history:
            clipboard.store(io.BytesIO(image))
            history.assert_not_called()

    @unittest.skipUnless(shutil.which('cliphist') and shutil.which('magick'), 'missing image tools')
    def test_real_synthetic_image_roundtrip(self):
        directory = clipboard.runtime_dir()
        def isolated_run(args, **kwargs):
            if args[0] == 'wl-copy':
                self.assertEqual(args, ['wl-copy', '--type', 'image/' + fmt])
                self.assertEqual(kwargs['input'], data)
                return result(b'')
            self.assertIn(args[0], ('cliphist', 'magick'))
            if args[0] == 'cliphist':
                self.assertEqual(args[args.index('-db-path') + 1], str(directory / 'db'))
            else:
                self.assertEqual(kwargs['env'].get('MAGICK_TEMPORARY_PATH'), str(directory))
            return subprocess_run(args, **kwargs)
        self.mock_run.side_effect = isolated_run
        for fmt in ('png', 'jpeg'):
            data = subprocess_run(['magick', '-size', '8x8', 'xc:blue', fmt + ':-'], capture_output=True, check=True).stdout
            with patch.object(clipboard, 'safe_source', return_value={'image/' + fmt}):
                clipboard.store(io.BytesIO(data))
            row = clipboard.list_entries()[0]
            self.assertTrue(row['image'])
            self.assertTrue(clipboard.select('thumbnail', row['token']).startswith('data:image/png;base64,'))
            clipboard.select('copy', row['token'])
            self.assertEqual(self.mock_run.call_args.args[0][0], 'wl-copy')

    def test_single_watch_accepts_text_and_images_and_drops_protocol_logging(self):
        with patch.object(clipboard.os, 'execvpe') as execute, patch.dict(os.environ, {'WAYLAND_DEBUG': '1'}):
            clipboard.watch()
        self.assertEqual(execute.call_args.args[1][:2], ['wl-paste', '--watch'])
        self.assertEqual(execute.call_args.args[1][-1], 'store')
        self.assertNotIn('WAYLAND_DEBUG', execute.call_args.args[2])

    def test_startup_selection_is_skipped_without_reading_it(self):
        with patch.object(clipboard.os, 'execvpe'):
            clipboard.watch()
        stream = Mock()
        clipboard.store(stream)
        stream.read.assert_not_called()
        self.mock_run.assert_not_called()
        self.assertFalse((clipboard.runtime_dir() / 'skip-first').exists())

    def test_cliphist_arguments_force_private_database_and_bounds(self):
        self.mock_run.side_effect = [result(b'')]
        directory = clipboard.runtime_dir()
        clipboard.cliphist(directory, 'store', b'synthetic')
        args = self.mock_run.call_args.args[0]
        self.assertEqual(args[args.index('-config-path') + 1], '/dev/null')
        self.assertEqual(args[args.index('-db-path') + 1], str(directory / 'db'))
        self.assertEqual(args[args.index('-max-items') + 1], str(clipboard.MAX_ITEMS))

    @unittest.skipUnless(shutil.which('cliphist'), 'cliphist not installed')
    def test_real_cliphist_only_with_isolated_synthetic_history(self):
        # Allow only cliphist on our temp database, never wl-paste or wl-copy.
        real_run = subprocess_run
        def isolated_run(args, **kwargs):
            self.assertEqual(args[0], 'cliphist')
            self.assertEqual(args[args.index('-db-path') + 1], str(self.root / 'minimal-clipboard/db'))
            return real_run(args, **kwargs)
        self.mock_run.side_effect = isolated_run
        directory = clipboard.runtime_dir()
        with clipboard.locked(directory):
            for number in range(clipboard.MAX_ITEMS + 3):
                clipboard.cliphist(directory, 'store', f'synthetic test entry {number}'.encode())
            entries = clipboard.cliphist(directory, 'list').splitlines()
            self.assertEqual(len(entries), clipboard.MAX_ITEMS)
            self.assertEqual(clipboard.cliphist(directory, 'decode', entries[0]), b'synthetic test entry 102')
            clipboard.cliphist(directory, 'delete', entries[1])
            remaining = clipboard.cliphist(directory, 'list').splitlines()
            self.assertEqual(remaining, entries[:1] + entries[2:])
        self.assertEqual(stat.S_IMODE((directory / 'db').stat().st_mode), 0o600)
        self.assertLessEqual((directory / 'db').stat().st_size, clipboard.MAX_DB_BYTES)


subprocess_run = subprocess.run

if __name__ == '__main__':
    unittest.main()
