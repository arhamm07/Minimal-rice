"""Preview, install or undo Minimal Slate in the current Arch user account."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts import install, palette, restore

CLIP = 'minimal-clipboard.service'
WALL = 'minimal-wallpaper.service'
CORE = ['minimal-shell.service', 'hypridle.service', 'hyprpolkitagent.service']
KEYS = '.config/hypr/keybinds.lua'
EXTRAS = {pkg for group in install.APPS.values() for pkg in group}


def command(*args):
    subprocess.run(args, check=True)


def installed():
    return set(subprocess.check_output(['pacman', '-Qq'], text=True).splitlines())


def enabled(unit):
    result = subprocess.run(['systemctl', '--user', 'is-enabled', unit], capture_output=True, text=True)
    if result.returncode == 4:
        return False
    status = result.stdout.strip()
    if status not in ('enabled', 'disabled', 'not-found', 'static') and not (
            not status and 'does not exist' in result.stderr):
        raise RuntimeError(f'Cannot safely manage {unit}: {status} {result.stderr}')
    return status == 'enabled'


def preference(key):
    path = '/org/gnome/desktop/interface/' + key
    return subprocess.check_output(['dconf', 'read', path], text=True).strip() or None


def arguments(argv):
    parser = argparse.ArgumentParser(prog='./' + argv[0] + '.sh', description=__doc__)
    parser.add_argument('--apply', action='store_true', help='carry out the preview')
    parser.add_argument('--list-apps', action='store_true', help='show optional packages')
    parser.add_argument('--remove-packages', action='store_true', help='remove deselected extras installed here')
    if argv[0] == 'install':
        parser.add_argument('--replace', action='store_true', help='back up and replace conflicting files')
        parser.add_argument('--with', dest='add', action='append', default=[], metavar='APPS')
        parser.add_argument('--without', dest='drop', action='append', default=[], metavar='APPS')
    else:
        parser.add_argument('--apps', dest='drop', action='append', default=[], metavar='APPS',
                            help='remove only these extras')
    return parser.parse_args(argv[1:])


def expand(groups):
    names = {item.strip() for group in groups for item in group.split(',')}
    unknown = names - install.APPS.keys() - {'all'}
    if unknown:
        raise ValueError('Unknown selection. See --list-apps: ' + ', '.join(sorted(unknown)))
    return set(install.APPS) if 'all' in names else names


def target(home, rel):
    path = home / rel
    if Path(rel).is_absolute() or '..' in Path(rel).parts or not path.parent.resolve().is_relative_to(home.resolve()):
        raise ValueError(f'Unsafe path: {rel}')
    return path


def generated(home):
    colors = palette.current(home)
    outputs = palette.themed_files(colors, True)
    empty = home/'.local/state/minimal-slate/.reference'
    for path, (_, data) in palette.folder_changes(empty, colors, colors).items():
        outputs[str(Path(palette.ICON_ROOT)/path.relative_to(empty))] = data
    return {k: hashlib.sha256(v).hexdigest() for k, v in outputs.items()}


def main(home, argv):
    args = arguments(argv)
    if args.list_apps:
        for name, packages in install.APPS.items():
            print(f'{name:12}', *packages)
        return
    installing = argv[0] == 'install'
    full = not installing and not args.drop
    drop = expand(args.drop)
    record = target(home, palette.RECEIPT)
    if record.is_symlink():
        raise ValueError('Refusing linked installation record')
    if record.exists():
        state = json.loads(record.read_text())
    elif installing:
        state = dict(files={}, apps=[], units={}, prefs={}, packages=[])
    else:
        print('No installer record. Nothing to remove.')
        return

    def save():
        restore.replace(record, json.dumps(state, indent=2).encode(), 0o600)

    owned = state['files']
    rendered = generated(home) if owned else {}

    def managed(rel):
        if rel not in owned:
            return False
        digest = restore.fingerprint(target(home, rel))
        if digest is None:
            return False
        if digest in (owned[rel]['after'], rendered.get(rel)):
            return True
        if rel == palette.LOCK:
            colors = palette.current(home)
            previous = (palette.ember_lock(colors), palette.previous_ember_file(rel, None, colors))
            return digest in {hashlib.sha256(data).hexdigest() for data in previous}
        return False

    apps = set() if full else (set(state['apps']) | expand(getattr(args, 'add', []))) - drop
    needed = set(install.REQUIRED)
    if not install.local_runtime(home):
        needed.add('quickshell')
    for name in apps:
        needed.update(install.APPS[name])
    existing = installed()
    missing = sorted(needed - existing) if installing else []
    removable = sorted((set(state['packages']) & existing & EXTRAS) - needed)
    prefixes = tuple(p for app, group in install.OPTIONAL.items() if app not in apps for p in group)
    undo = [rel for rel in owned if full or rel.startswith(prefixes)]
    files = install.profile(home, apps) if installing else {}
    if not installing and not full and managed(KEYS):
        files[KEYS] = install.keybinds(apps)
    units = CORE + ([CLIP] if 'clipboard' in apps else [])
    prefs = {'gtk-theme': 'Minimal-Slate-A', 'color-scheme': 'prefer-dark',
             'icon-theme': 'Papirus-Dark', 'cursor-theme': install.cursor(home),
             'font-name': 'JetBrainsMono Nerd Font 10', 'monospace-font-name': 'JetBrainsMono Nerd Font 11'}
    print('Full uninstall' if full else 'Lean desktop. Extras: ' + (', '.join(sorted(apps)) or 'none'))
    print('Install packages:', *missing or ['none'])
    print('Remove packages:' if args.remove_packages else 'Keep optional packages:', *removable or ['none'])
    if installing:
        print('Enable at next login:', *units)
        print('Desktop preferences:', prefs)
    elif full:
        print('Restore recorded services and preferences:', *state['units'], *state['prefs'])
    if not args.apply:
        if files:
            restore.apply_files(home, files)
        for rel in undo:
            if not rel.startswith(palette.ICON_ROOT + '/'):
                print('restore' if managed(rel) else 'preserve', rel)
        print('Preview only. Repeat with --apply to proceed.')
        return

    check_session(home)

    def preflight():
        for rel, data in files.items():
            previous = restore.fingerprint(target(home, rel))
            if previous is None or previous == hashlib.sha256(data).hexdigest() or managed(rel):
                continue
            if not getattr(args, 'replace', False):
                raise RuntimeError(f'Conflict in {rel}. Review the preview before using --replace.')

    preflight()
    if missing:
        command('sudo', 'pacman', '-S', '--needed', '--', *missing)
        current = installed()
        state['packages'] = sorted(set(state['packages']) | (current & set(missing)))
        save()
        if needed - current:
            raise RuntimeError('Required packages still missing')
        files = install.profile(home, apps)
        preflight()
    if installing:
        binary = home/'.local/bin/qs' if install.local_runtime(home) else Path('/usr/bin/qs')
        command(str(binary), '--version')
        for unit in units + [WALL]:
            if unit not in state['units']:
                state['units'][unit] = enabled(unit)
        for key, value in prefs.items():
            if key not in state['prefs']:
                state['prefs'][key] = [preference(key), repr(value)]
    state['apps'] = sorted(apps)
    save()
    for unit in CORE + [CLIP, WALL]:
        if unit in state['units'] and (full or (unit == CLIP and unit not in units)):
            if not state['units'][unit] and enabled(unit):
                command('systemctl', '--user', 'disable', unit)
            del state['units'][unit]
    for rel in undo:
        entry = owned[rel]
        dest = target(home, rel)
        backup = record.parent / entry['backup']
        if backup.resolve().parent != record.parent.resolve() or not backup.name.startswith('restore-'):
            raise ValueError('Unexpected backup location')
        src = target(backup, rel)
        if not managed(rel):
            print('Keeping later edit:', rel, 'Backup:', backup)
        elif restore.fingerprint(src) != entry['before']:
            raise RuntimeError(f'Backup changed: {src}')
        elif entry['before'] is None:
            dest.unlink()
        elif src.is_symlink():
            dest.unlink()
            dest.symlink_to(os.readlink(src))
        else:
            restore.replace(dest, src.read_bytes(), src.stat().st_mode & 0o777)
        del owned[rel]
    save()

    def remember(backup, entries):
        for rel, (before, after) in entries.items():
            entry = owned.setdefault(rel, dict(backup=backup.name, before=before))
            entry['after'] = after
        save()

    if files:
        restore.apply_files(home, files, True, before_write=remember)
    command('systemctl', '--user', 'daemon-reload')
    for key in prefs:
        if key not in state['prefs']:
            continue
        before, after = state['prefs'][key]
        current = preference(key)
        if installing and current == before:
            command('gsettings', 'set', install.SCHEMA, key, after)
        elif full and (current == after or (key == 'gtk-theme' and current == "'Minimal-Slate-B'")):
            if before is None:
                command('gsettings', 'reset', install.SCHEMA, key)
            else:
                command('gsettings', 'set', install.SCHEMA, key, before)
    if installing:
        for unit in units:
            if not enabled(unit):
                command('systemctl', '--user', 'enable', unit)
    if args.remove_packages and removable:
        command('sudo', 'pacman', '-R', '--', *removable)
        state['packages'] = sorted(set(state['packages']) - set(removable))
    if full:
        record.unlink()
    else:
        save()
    print('Sign out and back in to finish.')


def check_session(home):
    if os.geteuid() == 0 or install.ROOT != (home/'.config/quickshell/minimal').resolve():
        raise RuntimeError('Apply as your normal user from ~/.config/quickshell/minimal.')
    subprocess.run(['systemctl', '--user', 'show-environment'], stdout=subprocess.DEVNULL, check=True)


def cli(argv):
    try:
        main(Path.home(), argv)
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(str(error))


if __name__ == '__main__':
    cli(sys.argv[1:])
