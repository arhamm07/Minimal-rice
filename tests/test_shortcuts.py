from pathlib import Path
import unittest
from scripts import shortcuts


class ShortcutTests(unittest.TestCase):
    def test_current_bindings(self):
        text = (Path(__file__).parents[1]/'config/hypr/keybinds.lua').read_text()
        rows = shortcuts.parse(text)
        self.assertEqual(len(rows), text.count('hl.bind("'))
        self.assertTrue(any(r['keys'] == 'Super + /' for r in rows))
        self.assertTrue(any('1–9, 0' in r['keys'] for r in rows))
        self.assertTrue(all(r['label'] for r in rows))
        self.assertTrue(any(r['keys'] == 'Alt + Tab' for r in rows))
        self.assertTrue(any(r['keys'] == 'Super + D' for r in rows))

    def test_label_follows_key_change(self):
        self.assertEqual(shortcuts.parse('-- Custom\nhl.bind("SUPER + X", action) -- Files'),
                         [dict(group='Custom', keys='Super + X', label='Files')])
