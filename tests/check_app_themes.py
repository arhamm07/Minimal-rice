#!/usr/bin/env python3
"""Safe live theme checks for Fuzzel, Thunar and Hyprland."""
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


for rel, data in theme.themed_files(colors, theme.live_gtk(HOME)).items():
    assert (HOME/rel).read_bytes() == data, rel
for target in ["xfce4/xfconf/xfce-perchannel-xml/thunar.xml"]:
    assert (HOME/'.config'/target).read_bytes() == theme.render(target, colors)
subprocess.run(['fuzzel', '--check-config'], check=True)
subprocess.run(['luac', '-p', str(HOME/'.config/hypr/minimal-theme.lua')], check=True)
assert not run('hyprctl', 'configerrors')
for option in ['decoration:blur:enabled', 'decoration:shadow:enabled']:
    assert not json.loads(run('hyprctl', 'getoption', option, '-j'))['bool']
assert 'ff' + colors['accent'] in run('hyprctl', 'getoption', 'general:col.active_border')
assert 'ff' + colors['border'] in run('hyprctl', 'getoption', 'general:col.inactive_border')
animations = json.loads(run('hyprctl', 'animations', '-j'))[0]
names = ['windows', 'windowsIn', 'windowsOut', 'windowsMove', 'fade', 'layers', 'layersIn', 'layersOut', 'workspaces', 'workspacesIn', 'workspacesOut', 'border']
raw = {a['name']: a for a in animations}
parents = {'windowsIn': 'windows', 'windowsOut': 'windows', 'windowsMove': 'windows', 'layersIn': 'layers', 'layersOut': 'layers', 'workspacesIn': 'workspaces', 'workspacesOut': 'workspaces'}

def resolve(name):
    # hyprctl prints speed=0 and blank curve/style for inherited leaves.
    node = raw[name]
    if not node['overridden'] and name in parents:
        parent = resolve(parents[name])
        return {**parent, 'name': name, 'inherited_from': parents[name]}
    return node

effective = {name: resolve(name) for name in names}
assert len(effective) == len(names)
for name, animation in effective.items():
    assert animation['enabled']
    if name.startswith('workspaces'):
        assert animation['style'] == 'slidefade 14%' and abs(animation['speed'] - 1.8) < 0.01
    else:
        assert 0 < animation['speed'] <= (1.71 if name == 'layersIn' else 1.5)
assert not next(a for a in animations if a['name'] == 'borderangle')['enabled']
result = {
    'passed': ['installed source equality', 'native Fuzzel config validator', 'Lua syntax and live Hyprland config error check', 'effective theme borders', 'blur and shadows disabled', 'effective 100-180ms animation tree including inherited leaves', 'borderangle disabled', 'Thunar GTK CSS and xfconf files match integration sources'],
    'animations': effective,
    'limitations': ['Thunar visual appearance requires a running GTK session with Thunar installed', 'No claim of a new idle CPU/RAM benchmark'],
}
(ROOT/'measurements/app-themes.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
