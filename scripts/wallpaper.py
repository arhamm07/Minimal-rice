#!/usr/bin/env python3
"""On-demand wallpaper inventory and static swaybg session backend.

No file watching, periodic scans, or resident Python process. The serve command
replaces itself with swaybg. Images are never modified or deleted.
"""
import argparse
import json
import os
import re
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


def refresh_folders():
    """Request a normal reload in existing Thunar file views, never the active app by default."""
    try:
        clients = subprocess.run(['hyprctl', '-j', 'clients'], check=True, capture_output=True,
                                 text=True, timeout=3)
        commands = []
        for window in json.loads(clients.stdout):
            address = window.get('address', '')
            if (window.get('class', '').lower() not in ('thunar', 'org.xfce.thunar')
                    or not window.get('mapped') or window.get('hidden') or window.get('floating')
                    or 'Thunar' not in window.get('title', '')
                    or not re.fullmatch('0x[0-9a-fA-F]+', address)):
                continue
            command = 'hl.dsp.send_shortcut({mods="CTRL",key="r",window="address:' + address + '"})'
            commands.append(['hyprctl', 'dispatch', command])
        if not commands:
            return
        # The first reload invalidates cached icons. Thunar can draw the old
        # pixbuf for that frame, so repaint the same views once after GTK settles.
        for command in commands:
            subprocess.run(command, capture_output=True, timeout=3)
        time.sleep(.35)
        for command in commands:
            subprocess.run(command, capture_output=True, timeout=3)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass  # The saved icons still apply to newly opened windows.


def refresh_chooser():
    """GTK reads user CSS at startup. Leave active requests and other portals alone."""
    unit = 'xdg-desktop-portal-gtk.service'
    retry = ' Close any open file dialogs and press Apply again to refresh the file picker.'

    def run(*args):
        return subprocess.run(list(args), check=True, capture_output=True,
                              text=True, timeout=4).stdout.strip()

    try:
        if run('systemctl', '--user', 'show', '-p', 'ActiveState', '--value', unit) != 'active':
            return ''
        objects = run('busctl', '--user', '--list', '--auto-start=no', 'tree',
                      'org.freedesktop.impl.portal.desktop.gtk')
        if '/request/' in objects:
            return retry
        windows = json.loads(run('hyprctl', '-j', 'clients'))
        if any(w.get('class') == 'xdg-desktop-portal-gtk' for w in windows):
            return retry
        run('systemctl', '--user', 'try-restart', unit)
    except (OSError, ValueError, subprocess.SubprocessError):
        return retry
    return ''


def apply(image, mode, theme=None):
    # Keep ImageMagick and palette generation off the login and preview paths.
    if __name__ == '__main__':
        import palette
    else:
        from scripts import palette
    old = load_state()
    theme = theme or old.get('theme', 'wallpaper')
    image = validate_image(image)
    previous = STATE.read_bytes() if STATE.exists() else None
    home = Path.home()
    accent = palette.extract(home, image) if theme == 'wallpaper' else None
    colors = palette.dynamic(accent) if accent else palette.SAGE
    state = {'path': str(image), 'mode': mode, 'theme': theme}
    save_state(state)
    try:
        subprocess.run(['systemctl', '--user', 'enable', UNIT], check=True, capture_output=True, text=True)
        subprocess.run(['systemctl', '--user', 'restart', UNIT], check=True, capture_output=True, text=True)
        wait_for_backend()
        changed = palette.install(home, colors)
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
    if home / '.config/hypr/minimal-theme.lua' in changed:
        try:
            subprocess.run(['hyprctl', 'reload', 'config-only'], check=True, capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            message += ' Reload Hyprland to refresh borders.'
    if any(path.is_relative_to(home / palette.ICON_ROOT) for path in changed):
        refresh_folders()
    if home / '.config/gtk-3.0/gtk.css' in changed or old.get('chooser_pending'):
        warning = refresh_chooser()
        if warning:
            message += warning
            save_state(dict(state, chooser_pending=True))
    return dict(state, message=message)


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
