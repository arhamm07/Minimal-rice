import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import palette, restore, wallpaper


class PolishTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_foot_colors_follow_palette(self):
        colors = palette.dynamic('abcdef')
        data = wallpaper.foot_sequences(colors)
        self.assertEqual(data.count(b'\033]4;'), 16)
        self.assertIn(b'\033]4;2;#abcdef\033\\', data)
        self.assertIn(b'\033]11;#000000\033\\', data)
        self.assertIn(b'\033]12;#abcdef\033\\', data)
        self.assertNotIn(b'abcdef', wallpaper.foot_sequences(palette.SAGE))

    def test_live_files_and_edits(self):
        files = palette.gtk_files(palette.SAGE)
        backup = restore.apply_files(self.home, files, True)
        colors = palette.dynamic('abcdef')
        changed = palette.install(self.home, colors)
        self.assertEqual(len(changed), 8)
        self.assertFalse(palette.install(self.home, colors))
        for path in changed:
            self.assertIn('#abcdef', path.read_text())
        path = next(iter(changed))
        path.write_text('custom')
        with self.assertRaises(RuntimeError):
            palette.install(self.home, palette.SAGE)
        path.write_bytes(palette.gtk_files(colors)[str(path.relative_to(self.home))])
        palette.install(self.home, palette.SAGE)
        restore.undo(self.home, backup)
        self.assertFalse(path.exists())

    @patch('scripts.wallpaper.subprocess.run')
    def test_refresh_only_on_change(self, run):
        wallpaper.refresh_apps(self.home, set())
        run.assert_not_called()
        run.return_value.stdout = "'Minimal-Slate-A'\n"
        path = self.home/'.local/share/themes/Minimal-Slate-A/gtk-3.0/gtk.css'
        wallpaper.refresh_apps(self.home, {path})
        self.assertEqual(run.call_args.args[0][-1], 'Minimal-Slate-B')
        run.reset_mock()
        run.return_value.stdout = "'Custom'"
        wallpaper.refresh_apps(self.home, {path})
        self.assertEqual(run.call_count, 1)

    def test_previous_generated_prompt_upgrades_without_accepting_edits(self):
        prompt = self.home/'.config/zsh/minimal-prompt.zsh'
        prompt.parent.mkdir(parents=True)
        header = (palette.CONFIG/'zsh/minimal-prompt.zsh').read_text().splitlines(True)[:4]
        legacy = ''.join(header) + "  PROMPT='%F{#add7c7}%3~%f %(?.%F{#8d9da8}›.%F{#d99b9b}%? ›)%f '\nfi\n"
        prompt.write_text(legacy)
        palette.install(self.home, palette.dynamic('abcdef'))
        self.assertIn('$TERM == foot', prompt.read_text())
        prompt.write_text(legacy + '# custom')
        with self.assertRaises(RuntimeError):
            palette.install(self.home, palette.SAGE)
