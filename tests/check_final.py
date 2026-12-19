#!/usr/bin/env python3
"""Non-disruptive final acceptance. Restarts only this bar, never the session."""
import json
import os
from pathlib import Path
import re
import subprocess
import time

PROJECT = Path(__file__).resolve().parents[1]
UNIT = 'minimal-shell.service'

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def ipc(method, *args):
    return run('qs', 'ipc', '-c', 'minimal', 'call', 'bar', method, *map(str, args))

def wait_for(predicate, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            if predicate(): return
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            pass
        time.sleep(.1)
    raise AssertionError('Timed out in final acceptance')

def pid():
    return int(run('systemctl', '--user', 'show', UNIT, '-p', 'MainPID', '--value'))

def ready():
    return pid() > 0 and len(json.loads(ipc('status'))['workspaces']) > 0

assert run('systemctl', '--user', 'is-enabled', UNIT) == 'enabled'
assert run('systemctl', '--user', 'is-active', UNIT) == 'active'
wait_for(ready)
original_pid = pid()
subprocess.run(['qs', '-c', 'minimal', '--no-duplicate', '--daemonize'], check=True)
assert pid() == original_pid
assert len(re.findall(r'Process ID:', run('qs', 'list', '--all'))) == 1

# Exercise managed restart, not a reboot/logout or application restart.
subprocess.run(['systemctl', '--user', 'restart', UNIT], check=True)
wait_for(ready)
assert pid() != original_pid
restart_pid = pid()
# SIGKILL only this owned service process, to check bounded crash recovery, no core dump.
subprocess.run(['systemctl', '--user', 'kill', '--kill-whom=main', '--signal=SIGKILL', UNIT], check=True)
wait_for(lambda: ready() and pid() != restart_pid, timeout=15)
assert int(run('systemctl', '--user', 'show', UNIT, '-p', 'NRestarts', '--value')) >= 1

for mode in ['controls', 'wifi', 'bluetooth', 'calendar', 'power', 'wallpaper', 'stats']:
    ipc('closePopup')
    ipc('openPopup', mode)
    wait_for(lambda: json.loads(ipc('popupStatus'))['contentLoaded'])
    # Real compositor key delivery through the current native Lua dispatcher.
    response = run('hyprctl', 'dispatch', 'hl.dsp.send_shortcut({mods="", key="Escape"})')
    assert response == 'ok', response
    wait_for(lambda: not json.loads(ipc('popupStatus'))['loaded'])

# Final clean short reload of the source exercises QML hot reload with managed service.
source = PROJECT / 'Bar.qml'
source.touch()
wait_for(ready)
assert pid() > 0
ipc('closePopup')
assert not run('hyprctl', 'configerrors')
desktop_config = (Path.home()/'.config/hypr/keybinds.lua').read_text()
assert 'hl.bind("SUPER + SHIFT + W"' in desktop_config
assert 'qs ipc -c minimal call bar openPopup wallpaper' in desktop_config

stable_pid = pid()
def ticks():
    fields = Path(f'/proc/{stable_pid}/stat').read_text().rsplit(')', 1)[1].split()
    return int(fields[11]) + int(fields[12])

def memory():
    result = {}
    for line in Path(f'/proc/{stable_pid}/smaps_rollup').read_text().splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            if value.strip().endswith('kB'):
                result[key] = int(value.split()[0])
    return result

start_memory = memory()
start_ticks = ticks()
start = time.monotonic()
time.sleep(120)
elapsed = time.monotonic() - start
assert pid() == stable_pid, 'Unexpected shell restart during resource sample'
assert run('systemctl', '--user', 'is-active', UNIT) == 'active'
state = json.loads(ipc('popupStatus'))
assert not state['loaded'] and not state['contentLoaded']
result = {
    'sample_seconds': round(elapsed, 3),
    'cpu_percent_one_core': round((ticks()-start_ticks)/os.sysconf('SC_CLK_TCK')/elapsed*100, 4),
    'start_memory_kib': start_memory,
    'memory_kib': memory(),
    'service_pid': stable_pid,
    'service_enabled': True,
    'service_restarts': int(run('systemctl', '--user', 'show', UNIT, '-p', 'NRestarts', '--value')),
    'popup_state': state,
    'passed': ['session service enabled and active', 'duplicate launch prevented',
               'managed restart', 'single controlled crash automatically recovered',
               'real Escape input dismisses all seven popups and unloads content',
               'QML hot reload', 'requested wallpaper keybinding present and Hyprland config error-free',
               'same service process survived 120-second closed-popup sample'],
    'known_limitations': ['user-local runtime must be rebuilt after future Qt updates',
                          'no real login/logout, suspend/resume, hotplug, power execution or connectivity toggles tested',
                          'live sample, not controlled idle or long-term stability guarantee; GPU allocations partially excluded']
}
(PROJECT/'measurements/final-compatible.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
