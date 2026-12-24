"""Read the labels in the current Hyprland bindings without executing Lua."""
import json
from pathlib import Path
import re


def parse(text):
    rows = []
    group = 'Shortcuts'
    names = {'SUPER': 'Super', 'SHIFT': 'Shift', 'ALT': 'Alt', 'slash': '/',
             'mouse:272': 'Left drag', 'mouse:273': 'Right drag', 'Return': 'Enter'}
    for line in text.splitlines():
        if line.startswith('-- '):
            group = line[3:].split('.')[0]
        match = re.match(r'\s*hl\.bind\("([^"]+)"(\s*\.\. key)?,.*\)\s*-- (.+)$', line)
        if not match:
            continue
        keys, number, label = match.groups()
        if number:
            keys += '1–9, 0'
        keys = ' + '.join(names.get(k, k.removeprefix('XF86')) for k in keys.split(' + '))
        rows.append(dict(group=group, keys=keys, label=label))
    return rows


if __name__ == '__main__':
    print(json.dumps(parse((Path.home()/'.config/hypr/keybinds.lua').read_text())))
