#!/usr/bin/env python3
"""Read-only checks. Does not lock, power off displays or suspend."""
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()


def run(*args):
    return subprocess.check_output(args, text=True).strip()


for target, source in [('hypr/minimal-scrolling.lua', 'scrolling.lua'),
                       ('hypr/hypridle.conf', 'hypridle.conf'),
                       ('kitty/minimal-slate.conf', 'kitty.conf')]:
    assert (HOME/'.config'/target).read_bytes() == (ROOT/'integration'/source).read_bytes()
assert (HOME/'.local/bin/minimal-lock').read_bytes() == (ROOT/'integration/minimal-lock').read_bytes()
assert run('systemctl', '--user', 'is-active', 'hypridle.service') == 'active'
assert run('systemctl', '--user', 'is-enabled', 'hypridle.service') == 'enabled'
assert len(run('pgrep', '-u', str(HOME.stat().st_uid), '-x', 'hypridle').splitlines()) == 1
idle_pid = int(run('systemctl', '--user', 'show', '-p', 'MainPID', '--value', 'hypridle.service'))
inhibitors = json.loads(run('busctl', '--system', '--json=short', 'call', 'org.freedesktop.login1',
                            '/org/freedesktop/login1', 'org.freedesktop.login1.Manager', 'ListInhibitors'))['data'][0]
assert any(row[0] == 'sleep' and row[3] == 'delay' and row[5] == idle_pid for row in inhibitors)
shell_pid = int(run('systemctl', '--user', 'show', '-p', 'MainPID', '--value', 'minimal-shell.service'))
owner = json.loads(run('busctl', '--user', '--json=short', 'call', 'org.freedesktop.DBus',
                       '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
                       's', 'org.freedesktop.Notifications'))['data'][0]
assert owner == shell_pid and shell_pid > 0, 'Notifications are not owned by the managed shell'
logs = run('journalctl', '--user', '-u', 'hypridle.service', '-b', '--no-pager')
assert 'Registered timeout rule for 600s' in logs and 'Registered timeout rule for 900s' in logs
assert 'inhibiting until the wayland session gets locked' in logs
assert 'Config has errors' not in logs
# Construct the Lua dispatchers only. Never dispatch a power action in this check.
for action in ('enable', 'disable'):
    expr = 'hl.dsp.dpms({ action = "' + action + '" })'
    assert expr in (ROOT/'integration/hypridle.conf').read_text()
    assert run('hyprctl', 'repl', f'type({expr})') == 'userdata'
assert not run('hyprctl', 'configerrors')
assert json.loads(run('hyprctl', 'getoption', 'general:layout', '-j'))['str'] == 'scrolling'
assert json.loads(run('hyprctl', '-j', 'getoption', 'scrolling:column_width'))['float'] == 0.5
assert not json.loads(run('hyprctl', '-j', 'getoption', 'scrolling:wrap_focus'))['bool']
assert json.loads(run('hyprctl', '-j', 'getoption', 'scrolling:fullscreen_on_one_column'))['bool']
bindings = json.loads(run('hyprctl', '-j', 'binds'))
for key in ['left', 'right', 'j', 'minus', 'equal', 'bracketleft', 'bracketright', 'f', 'l']:
    assert len([b for b in bindings if b['modmask'] == 64 and b['key'].lower() == key]) == 1, key
for key in ['left', 'right']:
    assert len([b for b in bindings if b['modmask'] == 65 and b['key'].lower() == key]) == 1
    assert len([b for b in bindings if b['modmask'] == 72 and b['key'].lower() == key]) == 1
palette = run('kitty', '+runpy', 'from kitty.config import load_config; import os; '
              'o=load_config(os.path.expanduser("~/.config/kitty/kitty.conf")); '
              'print(o.background, o.foreground)')
assert palette == 'Color(21, 27, 33) Color(211, 220, 226)', palette
spec = importlib.util.spec_from_file_location('desktop_installer', ROOT/'integration/apply-desktop.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
if (HOME/'.zshrc').is_file():
    assert (HOME/'.config/zsh/minimal-prompt.zsh').read_bytes() == (ROOT/'integration/minimal-prompt.zsh').read_bytes()
    assert (HOME/'.zshrc').read_bytes().splitlines().count(installer.PROMPT_INCLUDE.encode()) == 1
    run('zsh', '-n', str(HOME/'.zshrc'))
backup = sorted(HOME.glob('minimal-desktop-backup-*'))[0]
original = (backup/'.config/hypr/hyprland.lua').read_text()
expected = original
for line in installer.REMOVED:
    expected = expected.replace(line, '-- Replaced by minimal-scrolling.lua')
expected += '\n-- Native scrolling layout and its non-conflicting controls.\n' + installer.INCLUDE + '\n'
expected += 'hl.bind("SUPER + L", hl.dsp.exec_cmd("$HOME/.local/bin/minimal-lock"))\n'
assert (HOME/'.config/hypr/hyprland.lua').read_text() == expected
result = {'passed': ['installed source equality', 'one active enabled Hypridle',
    'managed shell owns org.freedesktop.Notifications', 'active logind sleep delay inhibitor',
    '600/900-second listeners parsed', 'lock-before-sleep mode', 'DPMS dispatcher construction only',
    'error-free compositor config', 'native scrolling, half-width columns, single-column fill and no wrapping',
    'unique scrolling/lock/monitor bindings', 'real Kitty slate/sage config parser',
    'all unrelated Hyprland configuration preserved byte-for-byte'],
    'limitations': ['No real lock/unlock, suspend/resume or DPMS-off executed',
        'No new CPU/RAM overhead benchmark claimed']}
(ROOT/'measurements/desktop.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
