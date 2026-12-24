#!/usr/bin/env python3
"""On-demand Wayland screenshots. No daemon and no shell command interpolation.

Usage: screenshot.py [--notify] {region,window,display,focused-display}
JSON on stdout describes saved/cancelled/error status. Cancellation exits 0.
A clipboard failure exits 1 but preserves the saved image and reports its path.
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

ROOT = Path.home() / 'Pictures' / 'Screenshots'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'


class Cancelled(Exception):
    """User dismissed the region selector without taking a screenshot."""


def command(args, **kwargs):
    return subprocess.run(args, check=True, stderr=subprocess.PIPE, **kwargs)


def hypr_json(subject):
    result = command(['hyprctl', '-j', subject], stdout=subprocess.PIPE,
                     text=True, timeout=5)
    return json.loads(result.stdout)


def geometry(x, y, width, height):
    if any(type(value) is not int for value in (x, y, width, height)):
        raise ValueError('Screenshot geometry must contain integer coordinates.')
    if width <= 0 or height <= 0:
        raise ValueError('Screenshot selection has no area.')
    return f'{x},{y} {width}x{height}'


def capture_args(mode):
    if mode == 'region':
        result = subprocess.run(['slurp', '-f', '%x,%y %wx%h'],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, check=False)
        if result.returncode == 1 or (result.returncode == 0 and not result.stdout.strip()):
            raise Cancelled()
        result.check_returncode()
        match = re.fullmatch(r'(-?\d+),(-?\d+) (\d+)x(\d+)', result.stdout.strip())
        if not match:
            raise ValueError('Region selector returned invalid geometry.')
        return ['-g', geometry(*(int(value) for value in match.groups()))]
    if mode == 'window':
        window = hypr_json('activewindow')
        if not isinstance(window, dict) or not window or window.get('mapped') is False or window.get('hidden') is True:
            raise ValueError('No visible active window to capture.')
        position, size = window.get('at'), window.get('size')
        if not isinstance(position, list) or len(position) != 2 or not isinstance(size, list) or len(size) != 2:
            raise ValueError('Active window has invalid geometry.')
        return ['-g', geometry(*position, *size)]
    if mode in ('display', 'focused-display'):
        monitors = hypr_json('monitors')
        if not isinstance(monitors, list):
            raise ValueError('Hyprland returned invalid monitor data.')
        focused = [monitor for monitor in monitors if isinstance(monitor, dict)
                   and monitor.get('focused') is True and not monitor.get('disabled', False)]
        if len(focused) != 1:
            raise ValueError('No unique focused display to capture.')
        name = focused[0].get('name')
        if not isinstance(name, str) or not name or '\x00' in name:
            raise ValueError('Focused display has no valid output name.')
        # Let grim handle scale and transform rather than converting physical pixels.
        return ['-o', name]
    raise ValueError('Unknown screenshot mode.')


def capture(mode):
    args = capture_args(mode)  # Cancel before creating any files or directories.
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    filename = None
    saved = False
    try:
        if os.fstat(directory).st_uid != os.getuid():
            raise ValueError('Screenshot directory must be owned by the current user.')
        os.fchmod(directory, 0o700)
        for _ in range(10):
            candidate = f'Screenshot-{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(6)}.png'
            try:
                descriptor = os.open(candidate, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                     0o600, dir_fd=directory)
                filename = candidate
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError('Could not allocate a unique screenshot filename.')
        with os.fdopen(descriptor, 'w+b', buffering=0) as image:
            command(['grim', '-t', 'png', *args, '-'], stdout=image, timeout=30)
            image.seek(0)
            if image.read(len(PNG_SIGNATURE)) != PNG_SIGNATURE:
                raise ValueError('Capture did not produce a PNG image.')
            image.flush()
            os.fsync(image.fileno())
            saved = True
            image.seek(0)
            path = str(ROOT / filename)
            try:
                command(['wl-copy', '--type', 'image/png'], stdin=image,
                        stdout=subprocess.DEVNULL, timeout=10)
            except (OSError, subprocess.SubprocessError) as error:
                return {'status': 'saved', 'path': path, 'copied': False,
                        'error': f'Screenshot saved, but clipboard copy failed: {error}'}
        return {'status': 'saved', 'path': path, 'copied': True}
    finally:
        try:
            if filename is not None and not saved:
                os.unlink(filename, dir_fd=directory)
        finally:
            os.close(directory)


def notify(result):
    """Bound action lifetime and leave capture status independent of the desktop."""
    if result['status'] == 'cancelled':
        return
    args = ['notify-send', '--app-name=Screenshot', '--expire-time=4500']
    try:
        if result['status'] != 'saved':
            command(args + ['--', 'Screenshot failed', 'Check capture permissions and free disk space.'],
                    timeout=3)
            return
        path = Path(result['path'])
        summary = 'Screenshot saved' if result['copied'] else 'Screenshot saved, clipboard copy failed'
        reply = command(args + ['--action', 'open=Open', '--', summary, f'~/Pictures/Screenshots/{path.name}'],
                        text=True, stdout=subprocess.PIPE, timeout=8)
        if reply.stdout.strip() == 'open' and path.is_file() and not path.is_symlink():
            subprocess.Popen(['xdg-open', str(path)], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('region', 'window', 'display', 'focused-display'))
    parser.add_argument('--notify', action='store_true', help='Show a desktop notification with an Open action')
    args = parser.parse_args(argv)
    try:
        result = capture(args.mode)
    except (Cancelled, KeyboardInterrupt):
        result = {'status': 'cancelled', 'copied': False}
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result = {'status': 'error', 'copied': False, 'error': str(error)}
    print(json.dumps(result), flush=True)
    if args.notify:
        notify(result)
    return 1 if 'error' in result else 0


if __name__ == '__main__':
    sys.exit(main())
