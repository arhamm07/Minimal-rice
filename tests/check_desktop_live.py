#!/usr/bin/env python3
"""Read-only checks. Does not lock, power off displays or suspend."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import palette as theme
colors = theme.current(HOME)


def run(*args):
    return subprocess.check_output(args, text=True).strip()


for target in ["hypr/hypridle.conf", "foot/minimal-slate.ini"]:
    assert (HOME/'.config'/target).read_bytes() == theme.render(target, colors)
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
for key in ['left', 'right', 'f', 'l', 'space', 'return', 'd', 'slash', 't', 'q']:
    assert len([b for b in bindings if b['modmask'] == 64 and b['key'].lower() == key]) == 1, key
for key in ['left', 'right']:
    assert len([b for b in bindings if b['modmask'] == 72 and b['key'].lower() == key]) == 1
for key in ['w', 'p']:
    assert len([b for b in bindings if b['modmask'] == 65 and b['key'].lower() == key]) == 1
run('foot', '--check-config', '--config', str(HOME/'.config/foot/foot.ini'))
for modifiers in (8, 9):
    assert sum(b['modmask'] == modifiers and b['key'].lower() == 'tab' for b in bindings) == 1
prompt = HOME/'.config/zsh/minimal-prompt.zsh'
if prompt.is_file():
    assert prompt.read_bytes() == theme.render('zsh/minimal-prompt.zsh', colors)
    run('zsh', '-n', str(prompt))
for module in (ROOT/'config/hypr').glob('*.lua'):
    if module.name in ('monitors.lua', 'settings.lua', 'keybinds.lua'):
        assert (HOME/'.config/hypr'/module.name).is_file()
        continue
    assert (HOME/'.config/hypr'/module.name).read_bytes() == theme.render('hypr/' + module.name, colors), module.name
result = {'passed': ['installed source equality', 'one active enabled Hypridle',
    'managed shell owns org.freedesktop.Notifications', 'active logind sleep delay inhibitor',
    '600/900-second listeners parsed', 'lock-before-sleep mode', 'DPMS dispatcher construction only',
    'error-free compositor config', 'native scrolling, half-width columns, single-column fill and no wrapping',
    'unique scrolling/lock/monitor bindings', 'real Foot theme config parser',
    'Hyprland loader and active theme match their templates, local modules present'],
    'limitations': ['No real lock/unlock, suspend/resume or DPMS-off executed',
        'No new CPU/RAM overhead benchmark claimed']}
if '--save' in sys.argv:
    (ROOT/'measurements/desktop.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
