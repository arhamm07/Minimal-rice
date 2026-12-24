"""Compare Quickshell DND to the visible Hyprland workspaces without changing focus."""
import json
from pathlib import Path
import subprocess
import time


def read(*args):
    return json.loads(subprocess.check_output(args, text=True))


def check():
    monitors = read('hyprctl', '-j', 'monitors')
    visible = {m['activeWorkspace']['id'] for m in monitors}
    fullscreen = {w['id'] for w in read('hyprctl', '-j', 'workspaces') if w['hasfullscreen']}
    status = read(Path.home()/'.local/bin/qs', 'ipc', '-c', 'minimal', 'call', 'notifications', 'status')
    return bool(visible & fullscreen), status['fullscreenQuiet'], status['dnd']


if __name__ == '__main__':
    for _ in range(10):
        expected, actual, manual = check()
        if actual == expected:
            break
        time.sleep(.1)
    print(f'Visible fullscreen: {expected}, automatic quiet: {actual}, manual DND: {manual}')
    assert actual == expected, 'Fullscreen DND must follow visible workspaces on every monitor'
