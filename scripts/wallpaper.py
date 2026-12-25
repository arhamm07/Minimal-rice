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

if __name__ == '__main__':
    import palette
else:
    from scripts import palette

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
            'theme': state.get('theme', 'wallpaper'), 'images': files, 'canUndo': bool(state.get('previous'))}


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


def foot_sequences(colors):
    # Only emit RGB values from our own rendered palette.
    data = palette.render('foot/minimal-slate.ini', colors).decode()
    ansi = re.findall(r'^(?:regular|bright)[0-7]=([0-9a-f]{6})$', data, re.M)
    codes = [(f'4;{i}', value) for i, value in enumerate(ansi)]
    codes.extend([(10, colors['text']), (11, colors['background']), (12, colors['accent'])])
    return ''.join(f'\033]{code};#{value}\033\\' for code, value in codes).encode()


def refresh_foot(colors):
    # Foot reads its config at launch. Update existing local windows once via OSC.
    payload = foot_sequences(colors)
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid != os.getuid() or os.readlink(proc/'exe') != '/usr/bin/foot':
                continue
            children = (proc/'task'/proc.name/'children').read_text().split()
        except OSError:
            continue
        for child in children:
            try:
                source = Path('/proc')/child/'fd/0'
                tty = os.readlink(source)
                if not re.fullmatch(r'/dev/pts/[0-9]+', tty):
                    continue
                fd = os.open(tty, os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK | os.O_NOFOLLOW)
                try:
                    stat = os.fstat(fd)
                    if (stat.st_uid == os.getuid() and os.getsid(int(child)) == int(child)
                            and os.path.samestat(stat, source.stat())):
                        os.write(fd, payload)
                finally:
                    os.close(fd)
            except OSError:
                continue


def refresh_apps(home, changed):
    message = ''
    if home / '.config/foot/minimal-slate.ini' in changed and home == Path.home():
        refresh_foot(palette.current(home))
    if any(path.is_relative_to(home / '.local/share/themes') for path in changed):
        # Switching names makes GTK reload the stylesheet in running clients.
        schema = 'org.gnome.desktop.interface'
        try:
            current = subprocess.run(['gsettings', 'get', schema, 'gtk-theme'], check=True,
                                     text=True, capture_output=True, timeout=3).stdout.strip().strip("'")
            a, b = 'Minimal-Slate-A', 'Minimal-Slate-B'
            if current in (a, b, 'Breeze-Dark'):
                subprocess.run(['gsettings', 'set', schema, 'gtk-theme', b if current == a else a],
                               check=True, capture_output=True, timeout=3)
        except (OSError, subprocess.SubprocessError):
            message += ' Reopen GTK apps to refresh colors.'
    return message


LOGIN = Path('/usr/share/sddm/themes/minimal-slate/theme.conf.user')


def sync_login(colors, target=None):
    """Only update the dedicated data file provisioned by the SDDM installer."""
    target = target or LOGIN
    accent = 'sage' if colors == palette.SAGE else colors['accent']
    if not re.fullmatch(r'sage|[a-f0-9]{6}', accent):
        return ' Invalid login accent.'
    data = f'[General]\nMinimalAccent={accent}\n'.encode()
    try:
        fd = os.open(target, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'r+b', buffering=0) as stream:
            before = stream.read(128)
            if before == data:
                return ''
            if not re.fullmatch(rb'\[General\]\nMinimalAccent=(sage|[a-f0-9]{6})\n', before):
                return ' Preserved custom login settings.'
            stream.seek(0)
            stream.write(data)
            stream.truncate()
    except FileNotFoundError:
        return ''
    except OSError:
        return ' Could not sync login colors.'
    return ''


def preview(image, theme):
    image = validate_image(image)
    accent = palette.extract(Path.home(), image) if theme == 'wallpaper' else None
    return dict(path=str(image), accent=accent or palette.SAGE['accent'],
                fallback=theme == 'wallpaper' and not accent)


def undo():
    saved = load_state().get('previous')
    if not isinstance(saved, dict):
        raise ValueError('No previous wallpaper saved.')
    try:
        image = validate_image(saved['path'])
    except (OSError, KeyError, ValueError, TypeError) as error:
        raise ValueError('Previous wallpaper unavailable. Restore the image first.') from error
    colors = saved.get('colors')
    if (saved.get('mode') not in ('fill', 'fit', 'center', 'stretch')
            or saved.get('theme') not in ('sage', 'wallpaper')
            or not isinstance(colors, dict)
            or (colors != palette.SAGE and (not isinstance(colors.get('accent'), str)
                                            or colors != palette.dynamic(colors['accent'])))):
        raise ValueError('Invalid previous wallpaper settings.')
    return apply(image, saved['mode'], saved['theme'], restore_colors=colors)


def apply(image, mode, theme=None, *, restore_colors=None):
    old = load_state()
    theme = theme or old.get('theme', 'wallpaper')
    image = validate_image(image)
    previous = STATE.read_bytes() if STATE.exists() else None
    home = Path.home()
    if restore_colors is None:
        result = preview(image, theme)
        colors = palette.SAGE if theme == 'sage' or result['fallback'] else palette.dynamic(result['accent'])
    else:
        colors = restore_colors
    state = {'path': str(image), 'mode': mode, 'theme': theme}
    if restore_colors is None and old.get('path'):
        current = dict(path=old['path'], mode=old.get('mode', 'fill'), theme=old.get('theme', 'wallpaper'))
        current_colors = palette.current(home)
        if state != current or colors != current_colors:
            state['previous'] = dict(current, colors=current_colors)
        elif old.get('previous'):
            state['previous'] = old['previous']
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
    if restore_colors is not None:
        message = 'Previous wallpaper and colors restored.'
    elif result['fallback']:
        message = 'Wallpaper applied. Using Sage because color extraction failed.'
    if home / '.config/hypr/minimal-theme.lua' in changed:
        try:
            subprocess.run(['hyprctl', 'reload', 'config-only'], check=True, capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            message += ' Reload Hyprland to refresh borders.'
    message += refresh_apps(home, changed)
    if any(path.is_relative_to(home / palette.ICON_ROOT) for path in changed):
        refresh_folders()
    if home / '.config/gtk-3.0/gtk.css' in changed or old.get('chooser_pending'):
        warning = refresh_chooser()
        if warning:
            message += warning
            save_state(dict(state, chooser_pending=True))
    if not (home / palette.RECEIPT).exists():
        message += sync_login(colors)
    return dict(state, message=message, canUndo='previous' in state)


def serve():
    state = load_state()
    image = validate_image(state.get('path', ''))
    mode = state.get('mode', 'fill')
    if mode not in {'fill', 'fit', 'center', 'stretch'}:
        mode = 'fill'
    os.execv('/usr/bin/swaybg', ['swaybg', '--output', '*', '--image', str(image), '--mode', mode])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['list', 'apply', 'serve', 'validate', 'preview', 'undo'])
    parser.add_argument('path', nargs='?')
    parser.add_argument('--mode', choices=['fill', 'fit', 'center', 'stretch'], default='fill')
    parser.add_argument('--theme', choices=['wallpaper', 'sage'])
    args = parser.parse_args()
    try:
        if args.action == 'list':
            result = inventory()
        elif args.action == 'preview':
            result = preview(args.path or '', args.theme or 'wallpaper')
        elif args.action == 'undo':
            result = undo()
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
