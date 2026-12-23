#!/usr/bin/env python3
"""On-demand wallpaper inventory and static swaybg session backend.

No file watching, periodic scans, or resident Python process. The serve command
replaces itself with swaybg. Images are never modified or deleted.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path.home() / 'Pictures/Wallpapers'
STATE = Path.home() / '.local/state/minimal-shell/wallpaper.json'
SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp'}
UNIT = 'minimal-wallpaper.service'


def load_state():
    try:
        state = json.loads(STATE.read_text())
        return state if isinstance(state, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def validate_image(value):
    image = Path(value).expanduser().resolve(strict=True)
    root = ROOT.resolve()
    if not image.is_relative_to(root) or not image.is_file() or image.suffix.lower() not in SUFFIXES:
        raise ValueError('Choose a PNG, JPEG, or WebP image inside ~/Pictures/Wallpapers.')
    return image


def inventory():
    state = load_state()
    files = []
    if ROOT.is_dir():
        for candidate in ROOT.rglob('*'):
            if len(files) >= 2000:
                break
            if candidate.suffix.lower() not in SUFFIXES or not candidate.is_file():
                continue
            try:
                image = validate_image(candidate)
            except (OSError, ValueError):
                continue
            files.append({'name': str(candidate.relative_to(ROOT)), 'path': str(image), 'url': image.as_uri()})
    files.sort(key=lambda image: image['name'].casefold())
    return {'root': str(ROOT), 'selected': state.get('path', ''), 'mode': state.get('mode', 'fill'),
            'theme': state.get('theme', 'wallpaper'), 'images': files}


def save_state(value):
    STATE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = STATE.with_suffix('.json.new')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(STATE)


def wait_for_backend():
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        result = subprocess.run(['systemctl', '--user', 'show', UNIT, '-p', 'MainPID', '--value'], capture_output=True, text=True)
        try:
            pid = int(result.stdout.strip())
            if pid > 0 and Path(f'/proc/{pid}/comm').read_text().strip() == 'swaybg':
                time.sleep(0.1)
                subprocess.run(['systemctl', '--user', 'is-active', '--quiet', UNIT], check=True, capture_output=True, text=True)
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.1)
    raise RuntimeError('Static wallpaper backend did not start. Check journalctl --user -u ' + UNIT)


def apply(image, mode, theme=None):
    # Keep ImageMagick and palette generation off the login and preview paths.
    if __name__ == '__main__':
        import palette
    else:
        from scripts import palette
    theme = theme or load_state().get('theme', 'wallpaper')
    image = validate_image(image)
    previous = STATE.read_bytes() if STATE.exists() else None
    home = Path.home()
    accent = palette.extract(home, image) if theme == 'wallpaper' else None
    colors = palette.dynamic(accent) if accent else palette.SAGE
    save_state({'path': str(image), 'mode': mode, 'theme': theme})
    try:
        subprocess.run(['systemctl', '--user', 'enable', UNIT], check=True, capture_output=True, text=True)
        subprocess.run(['systemctl', '--user', 'restart', UNIT], check=True, capture_output=True, text=True)
        wait_for_backend()
        reload_hypr = palette.install(home, colors)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        if previous is not None:
            STATE.write_bytes(previous)
        elif STATE.exists():
            STATE.unlink()
        if previous is not None:
            subprocess.run(['systemctl', '--user', 'restart', UNIT], capture_output=True, text=True)
        else:
            subprocess.run(['systemctl', '--user', 'disable', '--now', UNIT], capture_output=True, text=True)
        raise RuntimeError('Could not apply wallpaper: ' + (getattr(error, 'stderr', '') or str(error))) from error
    message = 'Applied. Saved for login.'
    if theme == 'wallpaper' and not accent:
        message = 'Wallpaper applied. Using Sage because color extraction failed.'
    if reload_hypr:
        try:
            subprocess.run(['hyprctl', 'reload', 'config-only'], check=True, capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            message += ' Reload Hyprland to refresh borders.'
    return {'path': str(image), 'mode': mode, 'theme': theme, 'message': message}


def serve():
    state = load_state()
    image = validate_image(state.get('path', ''))
    mode = state.get('mode', 'fill')
    if mode not in {'fill', 'fit', 'center', 'stretch'}:
        mode = 'fill'
    os.execv('/usr/bin/swaybg', ['swaybg', '--output', '*', '--image', str(image), '--mode', mode])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['list', 'apply', 'serve', 'validate'])
    parser.add_argument('path', nargs='?')
    parser.add_argument('--mode', choices=['fill', 'fit', 'center', 'stretch'], default='fill')
    parser.add_argument('--theme', choices=['wallpaper', 'sage'])
    args = parser.parse_args()
    try:
        if args.action == 'list':
            result = inventory()
        elif args.action == 'apply':
            if not args.path:
                raise ValueError('No wallpaper selected.')
            result = apply(args.path, args.mode, args.theme)
        elif args.action == 'validate':
            result = {'path': str(validate_image(args.path or ''))}
        else:
            serve()
            return
        print(json.dumps(result))
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps({'error': str(error)}))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
