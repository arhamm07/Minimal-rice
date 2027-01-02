"""Preview or restore the curated Minimal Slate files. No service changes."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import tarfile
import tempfile

if __name__ == '__main__':
    import palette
else:
    from scripts import palette

ROOT = Path(__file__).resolve().parents[1]
ZIP_FILES = {'.config/Thunar/uca.xml', '.local/bin/thunar-extract-zip'}


def sources():
    files = {}
    for name in (ROOT / 'integration/snapshot-files.txt').read_text().splitlines():
        if not name or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Invalid snapshot path')
        files['.config/' + name] = ROOT / 'config' / name
    files['.local/bin/minimal-lock'] = ROOT / 'integration/minimal-lock'
    return files


def archive(home):
    """Save installed snapshot files and the live shell, without following links."""
    state = home / '.local/state/minimal-slate'
    state.mkdir(parents=True, exist_ok=True)
    shell = home / '.config/quickshell/minimal'
    files = [home / rel for rel in ZIP_FILES | sources().keys() | palette.gtk_files(palette.SAGE).keys()]
    files.append(home / '.local/state/minimal-shell/palette.json')
    for pattern in ('*.qml', '*.js', 'scripts/*.py', 'scripts/logout.sh'):
        files.extend(sorted(shell.glob(pattern)))
    with tempfile.NamedTemporaryFile(dir=state, prefix='desktop-', suffix='.tar.gz',
                                     delete=False) as out:
        try:
            with tarfile.open(fileobj=out, mode='w:gz') as tar:
                for path in files:
                    if path.is_symlink() or path.is_file():
                        tar.add(path, arcname=str(path.relative_to(home)), recursive=False)
        except BaseException:
            Path(out.name).unlink(missing_ok=True)
            raise
    return Path(out.name)


def fingerprint(path):
    if path.is_symlink():
        return 'link:' + os.readlink(path)
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f'Expected file at {path}')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(target, data, mode):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.chmod(tmp.name, mode)
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def snapshot(home, *, live=False):
    colors = palette.current(home)
    files = {rel: src.read_bytes() for rel, src in sources().items()}
    live = live or palette.live_gtk(home)
    files.update(palette.themed_files(colors, live))
    if live:
        for rel in ('.config/gtk-3.0/settings.ini', '.config/gtk-4.0/settings.ini'):
            files[rel] = files[rel].replace(b'gtk-theme-name=Breeze-Dark', b'gtk-theme-name=Minimal-Slate-A')
    for rel in ('.config/qt5ct/qt5ct.conf', '.config/qt6ct/qt6ct.conf'):
        files[rel] = files[rel].replace(b'@HOME@', os.fsencode(home))
    return files


def restore(home, apply=False):
    return apply_files(home, snapshot(home), apply)


def apply_files(home, files, apply=False, *, replace_existing=True, before_write=None):
    changes = {}
    for rel, data in files.items():
        target = home / rel
        if not target.parent.resolve().is_relative_to(home.resolve()):
            raise ValueError(f'Outside home: {rel}')
        before = fingerprint(target)
        after = hashlib.sha256(data).hexdigest()
        executable = rel in ('.local/bin/minimal-lock', '.local/bin/qs', '.local/bin/thunar-extract-zip')
        if before == after and (not executable or os.access(target, os.X_OK)):
            continue
        if not rel.startswith(palette.ICON_ROOT + '/'):
            print('create' if before is None else 'replace', rel)
        changes[rel] = (data, 0o755 if executable else 0o600, before, after)
    icons = sum(rel.startswith(palette.ICON_ROOT + '/') for rel in changes)
    if icons:
        print('Papirus folder icons to install or update:', icons)
    if not changes:
        if apply and palette.LOCK in files:
            palette.cache_lock(home, palette.current(home))
        print('Snapshot matches.')
        return
    if not apply:
        print('Preview only. Use --apply to install.')
        return
    if not replace_existing and any(item[2] is not None for item in changes.values()):
        raise RuntimeError('Existing files differ. Review the preview before using --replace.')
    state = home / '.local/state/minimal-slate'
    state.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='restore-', dir=state))
    print('Backup:', backup)
    for rel, (_, _, before, _) in changes.items():
        if before is not None:
            dest = backup / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(home / rel, dest, follow_symlinks=False)
    manifest = {k: [v[2], v[3]] for k, v in changes.items()}
    (backup / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    if before_write:
        before_write(backup, manifest)
    for rel, (data, mode, before, _) in changes.items():
        if fingerprint(home / rel) != before:
            raise RuntimeError(f'Changed during restore: {rel}')
        replace(home / rel, data, mode)
    if palette.LOCK in files:
        palette.cache_lock(home, palette.current(home))
    return backup


def undo(home, backup):
    if backup.resolve().parent != (home / '.local/state/minimal-slate').resolve():
        raise ValueError('Expected a local restore backup')
    entries = json.loads((backup / 'manifest.json').read_text())
    allowed = ZIP_FILES | sources().keys() | palette.gtk_files(palette.SAGE).keys() | {'.local/bin/qs', '.zshrc'}
    for rel in entries.keys() - allowed:
        path = Path(rel)
        if (path.parent.parent.parent == Path(palette.ICON_ROOT)
                and path.parent.name == 'places'
                and re.fullmatch(r'\d+x\d+(?:@\d+x)?', path.parent.parent.name)
                and path.name in {name + '.svg' for name in palette.FOLDERS}):
            allowed.add(rel)
    if not entries.keys() <= allowed:
        raise ValueError('Unknown restore paths')
    for rel, (before, after) in entries.items():
        if not (home / rel).parent.resolve().is_relative_to(home.resolve()):
            raise ValueError(f'Outside home: {rel}')
        if fingerprint(home / rel) not in (before, after):
            raise RuntimeError(f'Preserving newer edits in {rel}. Rollback cancelled.')
        if fingerprint(backup / rel) != before:
            raise RuntimeError(f'Backup mismatch: {rel}')
    for rel, (before, _) in entries.items():
        target, saved = home / rel, backup / rel
        if before is None:
            target.unlink(missing_ok=True)
        elif saved.is_symlink():
            target.unlink(missing_ok=True)
            target.symlink_to(os.readlink(saved))
        else:
            replace(target, saved.read_bytes(), saved.stat().st_mode & 0o777)
    print('Restored prior files.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--apply', action='store_true')
    group.add_argument('--undo', type=Path, metavar='BACKUP')
    group.add_argument('--backup', action='store_true', help='Archive live desktop files locally')
    args = parser.parse_args()
    if args.backup:
        print(archive(Path.home()))
    elif args.undo:
        undo(Path.home(), args.undo)
    else:
        restore(Path.home(), args.apply)
