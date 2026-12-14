#!/usr/bin/env python3
"""Live integration check. Temporarily mutes/adjusts audio, then restores it."""
import json
import os
from pathlib import Path
import re
import subprocess
import time

PROJECT = Path(__file__).resolve().parents[1]

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def ipc(action, *args):
    return run('qs', 'ipc', '-c', 'minimal', 'call', 'bar', action, *map(str, args))

def status():
    return json.loads(ipc('status'))

def wait_for(predicate, seconds=4):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(0.1)
    raise AssertionError('Timed out waiting for native service update')

before = status()
volume = run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@')
original_level = float(re.search(r'Volume: ([0-9.]+)', volume).group(1))
original_mute = '[MUTED]' in volume
try:
    ipc('toggleMute')
    wait_for(lambda: ('[MUTED]' in run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@')) != original_mute)
    wait_for(lambda: (status()['volume'] == 'MUTE') != original_mute)
    # Perform volume adjustment while muted to avoid playing unwanted sound.
    subprocess.run(['wpctl', 'set-mute', '@DEFAULT_AUDIO_SINK@', '1'], check=True)
    ipc('adjustVolume', 0.05 if original_level < 0.95 else -0.05)
    wait_for(lambda: abs(float(re.search(r'Volume: ([0-9.]+)', run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@')).group(1)) - original_level) >= 0.03)
finally:
    subprocess.run(['wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', str(original_level)], check=True)
    subprocess.run(['wpctl', 'set-mute', '@DEFAULT_AUDIO_SINK@', str(int(original_mute))], check=True)

focused = next(w['id'] for w in before['workspaces'] if w['focused'])
assert ipc('activateWorkspace', focused) == 'true'
assert ipc('activateWorkspace', 2147483647) == 'false'
wait_for(lambda: any(w['id'] == focused and w['focused'] for w in status()['workspaces']))
assert before['wifiScanning'] == [False], 'Wi-Fi scanning should remain disabled'
assert before['network'] == 'Wi-Fi'  # This laptop is currently connected over Wi-Fi.
power = run('upower', '-i', '/org/freedesktop/UPower/devices/DisplayDevice')
if before['batteryPresent']:
    percentage = re.search(r'percentage:\s+(\d+)%', power).group(1)
    assert 'BAT ' + percentage + '%' in before['battery']
assert not run('hyprctl', 'configerrors')

pid = int(re.search(r'Process ID: (\d+)', run('qs', 'list', '--all')).group(1))
def ticks():
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    return int(fields[11]) + int(fields[12])

# Span a full minute to include a clock update, with no measurement subprocess loop.
clock_before = status()['clock']
a = ticks()
start = time.monotonic()
time.sleep(65)
elapsed = time.monotonic() - start
cpu = (ticks() - a) / os.sysconf('SC_CLK_TCK') / elapsed * 100
assert status()['clock'] != clock_before, 'Minute clock did not advance'
mem = {}
for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
    if ':' in line:
        key, value = line.split(':', 1)
        if value.strip().endswith('kB'):
            mem[key] = int(value.strip().split()[0])
assert len(re.findall(r'Process ID:', run('qs', 'list', '--all'))) == 1
result = {'sample_seconds': round(elapsed, 3), 'cpu_percent_one_core': round(cpu, 4), 'memory_kib': mem, 'screens': before['screens'], 'status': status(), 'passed': ['native mute and volume actions, audio restored', 'native current-workspace activation', 'invalid workspace rejected', 'battery matches UPower', 'network matches current Wi-Fi connection, scanning disabled', 'minute clock advanced', 'one process', 'no Hyprland config errors'], 'limitations': 'No pointer automation, disconnect, battery removal, suspend, or service-restart testing. Live sample, not controlled idle. RSS/PSS exclude some GPU allocations.'}
(PROJECT / 'measurements/widgets.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
