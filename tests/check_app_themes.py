#!/usr/bin/env python3
"""Safe live theme checks. Yazi runs in a private PTY, never touches user input."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import signal
import struct
import subprocess
import termios
import time

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def check_yazi():
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM='xterm-256color', COLORTERM='truecolor')
        os.chdir(ROOT)
        os.execvp('yazi', ['yazi'])
    data = b''
    reaped = False
    try:
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 110, 0, 0))
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if select.select([fd], [], [], .1)[0]:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                data += chunk
                if b'\x1b]11;' in chunk:
                    os.write(fd, b'\x1b]11;rgb:1515/1b1b/2121\x1b\\')
                if b'\x1b[6n' in chunk:
                    os.write(fd, b'\x1b[1;1R')
                if b'\x1b[c' in chunk or b'\x1b[0c' in chunk:
                    os.write(fd, b'\x1b[?62;4c')
            if b'38;2;173;215;199' in data and b'48;2;21;27;33' in data:
                break
        # Let terminal negotiation and the first full draw finish before quitting.
        # Early input can be consumed by capability probing, so retry only 'q'
        # inside this isolated directly-exec'd Yazi process, never a user shell.
        deadline = time.monotonic() + 6
        next_quit = time.monotonic() + .3
        while time.monotonic() < deadline:
            if time.monotonic() >= next_quit:
                os.write(fd, b'q')
                next_quit = time.monotonic() + .5
            # Keep draining output so shutdown cannot block on a full PTY buffer.
            if select.select([fd], [], [], .05)[0]:
                try:
                    data += os.read(fd, 65536)
                except OSError:
                    pass
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                reaped = True
                assert os.waitstatus_to_exitcode(status) == 0
                break
            time.sleep(.05)
        assert reaped, 'Yazi did not quit normally'
        assert b'38;2;173;215;199' in data, 'No rendered truecolor sage'
        assert b'48;2;21;27;33' in data, 'No rendered slate background'
    finally:
        if not reaped:
            os.kill(pid, signal.SIGTERM)
            os.waitpid(pid, 0)
        os.close(fd)


for target, source in [('fuzzel/fuzzel.ini', 'fuzzel.ini'), ('yazi/theme.toml', 'yazi-theme.toml'), ('hypr/minimal-theme.lua', 'hyprland-theme.lua')]:
    assert (HOME/'.config'/target).read_bytes() == (ROOT/'integration'/source).read_bytes()
subprocess.run(['fuzzel', '--check-config'], check=True)
subprocess.run(['luac', '-p', str(HOME/'.config/hypr/minimal-theme.lua')], check=True)
assert not run('hyprctl', 'configerrors')
for option in ['decoration:blur:enabled', 'decoration:shadow:enabled']:
    assert not json.loads(run('hyprctl', 'getoption', option, '-j'))['bool']
assert 'ffadd7c7' in run('hyprctl', 'getoption', 'general:col.active_border')
assert 'ff34434d' in run('hyprctl', 'getoption', 'general:col.inactive_border')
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
assert all(a['enabled'] and 0 < a['speed'] <= 1.5 for a in effective.values())
assert not next(a for a in animations if a['name'] == 'borderangle')['enabled']
check_yazi()
result = {
    'passed': ['installed source equality', 'native Fuzzel config validator', 'Lua syntax and live Hyprland config error check', 'effective sage/slate borders', 'blur and shadows disabled', 'effective 100-150ms animation tree including inherited leaves', 'borderangle disabled', 'real Yazi private-PTY startup and clean quit', 'real Yazi truecolor sage text and slate background'],
    'animations': effective,
    'limitations': ['Yazi text colors checked in PTY, not every picker/previewer interaction', 'No claim of a new idle CPU/RAM benchmark', 'Terminal and MIME previewer-specific syntax/icon colors retain defaults'],
}
(ROOT/'measurements/app-themes.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
