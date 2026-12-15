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

    def metadata(self, klass='kitty', initial='kitty', types=b'text/plain\n'):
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
        self.mock_run.side_effect = [result(b'image/png\n')]
        self.assertFalse(clipboard.safe_source())

    def test_metadata_failures_are_closed(self):
        for error in (OSError('missing'), subprocess.TimeoutExpired('metadata', 5)):
            self.mock_run.side_effect = error
            self.assertFalse(clipboard.safe_source())
        for data in (b'not json', b'null', b'[]'):
            self.mock_run.side_effect = [result(b'text/plain\n'), result(data)]
            self.assertFalse(clipboard.safe_source())

    def test_store_is_bounded_utf8_text_only(self):
        with patch.object(clipboard, 'safe_source', return_value=True), patch.object(clipboard, 'cliphist') as history:
            for data in (b'', b'\xff', b'abc\x00def', b'x' * (clipboard.MAX_ENTRY_BYTES + 1)):
                clipboard.store(io.BytesIO(data))
            history.assert_not_called()
            clipboard.store(io.BytesIO(b'synthetic text\n'))
            history.assert_called_once_with(self.root / 'minimal-clipboard', 'store', b'synthetic text\n')

    def test_focus_change_before_store_is_rejected(self):
        with patch.object(clipboard, 'safe_source', side_effect=[True, False]), patch.object(clipboard, 'cliphist') as history:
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
        directory = clipboard.runtime_dir()
        db = directory / 'db'
        db.write_bytes(b'synthetic database')
        with patch.object(clipboard, 'choose', return_value=0):
            clipboard.clear()
        self.assertTrue(db.exists())
        with patch.object(clipboard, 'choose', return_value=1):
            clipboard.clear()
        self.assertFalse(db.exists())
        self.mock_run.assert_not_called()

    def test_picker_uses_index_not_arbitrary_text_and_disables_cache(self):
        for value in (b'-1', b'2', b'custom text'):
            self.mock_run.side_effect = [result(value)]
            self.assertIsNone(clipboard.choose([b'entry'], 'Clipboard > '))
        self.mock_run.side_effect = [result(b'0\n')]
        self.assertEqual(clipboard.choose([b'entry'], 'Clipboard > '), 0)
        args = self.mock_run.call_args.args[0]
        self.assertIn('--index', args)
        self.assertIn('--override=cache=/dev/null', args)
        self.assertIn('--override=namespace=minimal-clipboard', args)
        self.assertIsNone(self.mock_run.call_args.kwargs['timeout'])

    @unittest.skipUnless(shutil.which('fuzzel'), 'fuzzel not installed')
    def test_installed_fuzzel_accepts_picker_options(self):
        self.mock_run.side_effect = [result(b'0')]
        clipboard.choose([b'synthetic'], 'Clipboard > ', allow_delete=True)
        args = self.mock_run.call_args.args[0]
        self.assertEqual(args[0], 'fuzzel')
        self.process.stop()
        subprocess.run(['fuzzel', '--check-config', *args[1:]],
                       stdin=subprocess.DEVNULL, check=True, timeout=5)

    def test_missing_and_empty_history_show_message_without_copying(self):
        db = clipboard.runtime_dir() / 'db'
        for exists in (False, True):
            with self.subTest(exists=exists):
                if exists:
                    db.touch()
                self.mock_run.reset_mock()
                self.mock_run.side_effect = [result(b'ignored')]
                with patch.object(clipboard, 'cliphist', return_value=b'') as history:
                    clipboard.pick()
                self.assertEqual(history.call_count, int(exists))
                self.mock_run.assert_called_once()
                args = self.mock_run.call_args.args[0]
                self.assertEqual(args[0], 'fuzzel')
                self.assertIn('--prompt-only=Clipboard is empty', args)
                self.assertEqual(db.exists(), exists)

    def test_pick_copies_only_selected_decoded_entry(self):
        directory = clipboard.runtime_dir()
        (directory / 'db').write_bytes(b'synthetic database')
        entries = b'2\tsecond\n1\tfirst\n'
        with patch.object(clipboard, 'cliphist', side_effect=[entries, entries, b'first']) as history, patch.object(clipboard, 'choose', return_value=(1, False)):
            self.mock_run.side_effect = [result(b'')]
            clipboard.pick()
        self.assertEqual(history.call_args.args, (directory, 'decode', b'1\tfirst'))
        self.assertEqual(self.mock_run.call_args.args[0], ['wl-copy', '--type', 'text/plain;charset=utf-8'])
        self.assertEqual(self.mock_run.call_args.kwargs['input'], b'first')

    def test_delete_only_selected_entry_without_copy(self):
        directory = clipboard.runtime_dir()
        (directory / 'db').touch()
        entries = b'2\tsecond\n1\tfirst\n'
        self.mock_run.side_effect = subprocess.CalledProcessError(10, ['fuzzel'], output=b'1\n')
        with patch.object(clipboard, 'cliphist', side_effect=[entries, entries, b'']) as history:
            clipboard.pick()
        self.assertEqual(history.call_args.args, (directory, 'delete', b'1\tfirst'))
        self.mock_run.assert_called_once()

    def test_stale_delete_is_ignored(self):
        (clipboard.runtime_dir() / 'db').touch()
        self.mock_run.side_effect = subprocess.CalledProcessError(10, ['fuzzel'], output=b'0')
        with patch.object(clipboard, 'cliphist', side_effect=[b'1\told', b'1\tnew']) as history:
            clipboard.pick()
        self.assertEqual(history.call_count, 2)

    def test_pick_stale_entry_does_not_copy(self):
        directory = clipboard.runtime_dir()
        (directory / 'db').write_bytes(b'synthetic database')
        with patch.object(clipboard, 'cliphist', side_effect=[b'1\told\n', b'1\tnew\n']), patch.object(clipboard, 'choose', return_value=(0, False)):
            clipboard.pick()
        self.mock_run.assert_not_called()

    def test_watch_is_text_only_and_drops_protocol_logging(self):
        with patch.object(clipboard.os, 'execvpe') as execute, patch.dict(os.environ, {'WAYLAND_DEBUG': '1'}):
            clipboard.watch()
        self.assertEqual(execute.call_args.args[1][:4], ['wl-paste', '--type', 'text', '--watch'])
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
