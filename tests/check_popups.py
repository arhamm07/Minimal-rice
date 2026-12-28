#!/usr/bin/env python3
"""Safe live popup checks. Never confirms power actions or toggles connectivity."""
import json
import os
from pathlib import Path
import subprocess
import time
import sys

PROJECT = Path(__file__).resolve().parents[1]

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def ipc(method, *args):
    return run('qs', 'ipc', '-c', 'minimal', 'call', 'bar', method, *map(str, args))

def state():
    return json.loads(ipc('popupStatus'))

def wait(predicate):
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    raise AssertionError('Popup did not reach expected state: ' + str(state()))

def close():
    ipc('closePopup')
    wait(lambda: not state()['loaded'] and not state()['contentLoaded'])

def open_popup(mode):
    close()
    assert ipc('openPopup', mode) == 'true'
    wait(lambda: state()['mode'] == mode and state()['contentLoaded'])

def shell_pid():
    return int(run('systemctl', '--user', 'show', 'minimal-shell.service', '-p', 'MainPID', '--value'))

pid = shell_pid()
assert pid > 0, 'The managed shell is not running'

def memory():
    result = {}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if ':' in line:
            key, val = line.split(':', 1)
            if val.strip().endswith('kB'):
                result[key] = int(val.split()[0])
    return result

def layers():
    outputs = json.loads(run('hyprctl', '-j', 'layers'))
    return [layer for output in outputs.values() for level in output['levels'].values()
            for layer in level if layer['pid'] == pid]

def popups():
    return [l for l in layers() if l['namespace'] == 'minimal-popup']

def check_position(left):
    wait(lambda: len(popups()) == 1)
    monitor = next(m for m in json.loads(run('hyprctl', '-j', 'monitors')) if m['focused'])
    w, h = (round(monitor[k] / monitor['scale']) for k in ('width', 'height'))
    layer, = popups()
    x, y = layer['x'] - monitor['x'], layer['y'] - monitor['y']
    if left:
        assert (x, y) in ((6, 42), (8, 46)), layer
    else:
        assert 0 <= w - x - layer['w'] <= 20 and 0 < y < 80, layer

close()
assert ipc('openPopup', 'invalid') == 'false'
assert not state()['loaded']
# Private clipboard and notification content is tested separately with fixtures.
modes = ('controls', 'wifi', 'bluetooth', 'volume', 'battery', 'calendar', 'power',
         'wallpaper', 'stats', 'planner', 'shortcuts', 'overview', 'switcher')
for mode in modes:
    open_popup(mode)
    wait(lambda: len(popups()) == 1)
    if mode in ('controls', 'stats', 'wifi', 'bluetooth', 'volume', 'battery'):
        check_position(mode in ('controls', 'stats'))
    details = state()['details']
    if mode == 'controls':
        wait(lambda: not state()['details'].get('pendingBrightness', True))
        details = state()['details']
        expected = int(run('brightnessctl', '-m').split(',')[3].rstrip('%'))
        assert state()['details']['brightness'] == expected
        assert details['outputs'] >= 1
    elif mode == 'shortcuts':
        wait(lambda: state()['details']['count'] > 0 and state()['details']['focused'])
    elif mode == 'stats':
        wait(lambda: state()['details']['count'] > 0)
        assert state()['details']['sort'] in ('cpu', 'ram')
    elif mode == 'calendar':
        initial_month = details['month']
        ipc('changeMonth', 1)
        assert state()['details']['monthOffset'] == 1
        assert state()['details']['month'] != initial_month
        ipc('changeMonth', -1)
        assert state()['details']['month'] == initial_month
    elif mode == 'power':
        assert details['pendingAction'] == ''
        assert ipc('requestPower', 'invalid') == 'false'
        for action in ['Logout', 'Reboot', 'Shutdown']:
            assert ipc('requestPower', action) == 'true'
            assert state()['details']['pendingAction'] == action
            ipc('cancelPower')
            assert state()['details']['pendingAction'] == ''
    close()
    wait(lambda: not popups())

# Subpages must keep the original surface and its geometry in both directions.
open_popup('controls')
def popup_geometry():
    layer, = popups()
    return tuple(layer[k] for k in ('address', 'x', 'y', 'w', 'h'))

initial_geometry = popup_geometry()
for page in ('wifi', 'controls', 'bluetooth', 'controls'):
    reply = ipc('openDevicePage', page)
    assert reply == 'true', (page, reply, state()['mode'])
    wait(lambda: state()['mode'] == page and state()['contentLoaded'])
    assert popup_geometry() == initial_geometry
close()
wait(lambda: not popups())

if '--quick' in sys.argv:
    print('Popup checks passed')
    sys.exit(0)

if '--stress' in sys.argv:
    def sample():
        time.sleep(.4)
        assert shell_pid() == pid, 'Shell restarted during the test'
        assert not popups() and not state()['loaded']
        return {'pss_kib': memory()['Pss'], 'fds': len(list(Path(f'/proc/{pid}/fd').iterdir()))}

    samples = [sample()]
    for _ in range(3):
        for mode in modes:
            open_popup(mode)
            close()
            wait(lambda: not popups())
        samples.append(sample())
    print(json.dumps({'cycles': len(modes) * 3, 'samples': samples}))
    sys.exit(0)

warm_memory = memory()
for _ in range(10):
    for mode in ['controls', 'wifi', 'bluetooth', 'calendar', 'power', 'wallpaper', 'stats']:
        open_popup(mode)
        close()

after_cycles = memory()
assert not popups()
assert not any(json.loads(ipc('status'))['wifiScanning'])

def ticks():
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    return int(fields[11]) + int(fields[12])

start = time.monotonic()
before_ticks = ticks()
time.sleep(30)
duration = time.monotonic() - start
result = {
    'sample_seconds': round(duration, 3),
    'cpu_percent_one_core': round((ticks() - before_ticks) / os.sysconf('SC_CLK_TCK') / duration * 100, 4),
    'memory_kib': memory(),
    'warm_memory_kib': warm_memory,
    'after_70_cycles_memory_kib': after_cycles,
    'popup_state': state(),
    'passed': [f'{len(modes)} popup types load with exactly one extra compositor surface',
               'network and Bluetooth navigation preserves surface and geometry',
               'close destroys loader content and removes popup surface',
               'brightness read matches brightnessctl', 'output device list populated',
               'calendar month navigation', 'power selection and cancellation, no execution',
               '70 extra open/close cycles', 'no Wi-Fi scanning enabled'],
    'not_tested': ['real reboot/logout/shutdown/lock', 'wireless state changes',
                   'output switching', 'brightness/profile writes', 'pointer and keyboard input'],
    'notes': 'Short live sample, not leak proof or long-term idle guarantee. Qt and GPU caches may retain memory after UI destruction.'
}
(PROJECT / 'measurements/popups.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
