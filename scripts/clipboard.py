#!/usr/bin/env python3
"""Best-effort private text and image clipboard history for a Wayland session.

Opt-in: `watch` replaces this process with wl-paste. `store` is its callback.
`list` emits JSON previews. copy/delete/thumbnail take an opaque entry token.
`clear --confirm` removes history only, after confirmation in the popup.
The first watch callback is dropped to avoid capturing an existing selection.
If no initial callback arrives, the first new copy is conservatively skipped.

History lives only under XDG_RUNTIME_DIR (never ~/.cache), with 0700/0600
permissions, 100 entries, 64 KiB per text entry, 2 MiB per image, and a 16 MiB database ceiling.
Crossing that ceiling discards history, rather than allowing unbounded growth.
Stopping the supplied service removes its runtime directory. Runtime storage
is not encrypted and may be swapped by the OS. Same-user processes can read it.

Privacy is NOT guaranteed: hints are voluntary, focus is not clipboard source
identity, focus/MIME checks race with changes, browser password fields and
extensions are not identifiable by window class. Disable history when handling
secrets. The installed wl-clipboard manual says x-kde-passwordManagerHint sets
CLIPBOARD_STATE=sensitive. We reject both, and fail closed on missing state,
failed metadata queries, or unknown focus. No contents are logged.
"""
import argparse
import base64
import hashlib
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

MAX_ITEMS = 100
MAX_ENTRY_BYTES = 64 * 1024
MAX_IMAGE_BYTES = 2 * 1024 * 1024
TEXT = 'text/plain;charset=utf-8'
IMAGES = {'image/png': b'\x89PNG\r\n\x1a\n', 'image/jpeg': b'\xff\xd8\xff'}
MAX_DB_BYTES = 16 * 1024 * 1024
PASSWORD_CLASSES = (
    'keepass', 'bitwarden', '1password', 'onepassword', 'lastpass', 'dashlane',
    'enpass', 'protonpass', 'proton-pass', 'nordpass', 'passwordsafe',
    'password-safe', 'seahorse', 'passff', 'gopass', 'qtpass', 'roboform', 'kwallet',
)


def child_env():
    env = os.environ.copy()
    # Never inherit Wayland protocol tracing into clipboard helpers.
    env.pop('WAYLAND_DEBUG', None)
    return env


def run(args, *, data=None, timeout=5):
    env = child_env()
    if args[0] == 'magick':
        env['MAGICK_TEMPORARY_PATH'] = str(runtime_dir())
    return subprocess.run(args, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True,
                          timeout=timeout, env=env)


def private_directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise RuntimeError('Unsafe clipboard runtime directory')
    if stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('Clipboard runtime directory must have mode 0700')


def runtime_dir():
    value = os.environ.get('XDG_RUNTIME_DIR', '')
    if not value or not Path(value).is_absolute():
        raise RuntimeError('XDG_RUNTIME_DIR must be an absolute private runtime directory')
    root = Path(value)
    private_directory(root)
    directory = root / 'minimal-clipboard'
    directory.mkdir(mode=0o700, exist_ok=True)
    private_directory(directory)
    return directory


def check_database(directory):
    db = directory / 'db'
    if db.is_symlink():
        raise RuntimeError('Unsafe clipboard database')
    if db.exists():
        info = db.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise RuntimeError('Unsafe clipboard database')
        db.chmod(0o600)
        if info.st_size > MAX_DB_BYTES:
            db.unlink()


@contextmanager
def locked(directory):
    fd = os.open(directory / 'lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise RuntimeError('Unsafe clipboard lock')
        os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        check_database(directory)
        yield
        check_database(directory)
    finally:
        os.close(fd)


def cliphist(directory, operation, data=None):
    # Explicit empty config prevents a user's cliphist config overriding bounds
    # or redirecting private history to a persistent database.
    return run(['cliphist', '-config-path', '/dev/null', '-db-path', str(directory / 'db'),
                '-max-items', str(MAX_ITEMS), '-max-dedupe-search', str(MAX_ITEMS),
                '-preview-width', '100', operation], data=data).stdout


def safe_source():
    """Return permitted MIME types for the selection, or an empty set on rejection."""
    if os.environ.get('CLIPBOARD_STATE') != 'data':
        return set()
    try:
        types = run(['wl-paste', '--list-types']).stdout.decode('utf-8').splitlines()
        if any(value.strip().casefold() == 'x-kde-passwordmanagerhint' for value in types):
            return set()
        allowed = {value.casefold() for value in types if value.casefold() in IMAGES}
        if any(value.casefold().startswith('text/') for value in types):
            allowed.add(TEXT)
        if not allowed:
            return set()
        focus = json.loads(run(['hyprctl', '-j', 'activewindow']).stdout)
        classes = [focus.get('class'), focus.get('initialClass')]
        if not any(isinstance(value, str) and value.strip() for value in classes):
            return set()
        if any(denied in value.casefold() for value in classes
               if isinstance(value, str) for denied in PASSWORD_CLASSES):
            return set()
        return allowed
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return set()


def content_type(data):
    if not data or len(data) > MAX_IMAGE_BYTES:
        return None
    for mime, signature in IMAGES.items():
        if data.startswith(signature):
            return mime
    if len(data) <= MAX_ENTRY_BYTES and b'\0' not in data:
        try:
            data.decode('utf-8')
            return TEXT
        except UnicodeDecodeError:
            pass
    return None


def store(stream=None):
    # wl-paste may emit the already-present selection on watch startup. Drop
    # the first callback unconditionally, even if it is sensitive or empty.
    directory = runtime_dir()
    with locked(directory):
        startup = directory / 'skip-first'
        if startup.exists():
            startup.unlink()
            return
    # Reject sensitive offers before even reading the callback's stdin.
    allowed = safe_source()
    if not allowed:
        return
    limit = MAX_IMAGE_BYTES if allowed.intersection(IMAGES) else MAX_ENTRY_BYTES
    data = (stream if stream is not None else sys.stdin.buffer).read(limit + 1)
    mime = content_type(data)
    if mime not in allowed:
        return
    # Reduce (but cannot eliminate) the focus/selection race during delivery.
    if mime not in safe_source():
        return
    with locked(directory):
        cliphist(directory, 'store', data)


def entries(directory):
    db = directory / 'db'
    if not db.exists():
        return {}
    # Include the database generation so a clear and reused ID cannot select
    # unrelated content, even when the truncated preview is identical.
    generation = str(db.stat().st_mtime_ns).encode()
    return {hashlib.sha256(generation + b':' + line).hexdigest(): line
            for line in cliphist(directory, 'list').splitlines() if b'\t' in line}


def list_entries():
    directory = runtime_dir()
    with locked(directory):
        rows = []
        for token, line in entries(directory).items():
            label = line.partition(b'\t')[2].decode('utf-8', errors='replace')
            image = label.startswith('[[ binary data ') and label.endswith(' ]]')
            rows.append({'token': token, 'label': 'Image · ' + label[15:-3] if image else label,
                         'image': image})
        return rows


def select(operation, token):
    directory = runtime_dir()
    with locked(directory):
        entry = entries(directory).get(token)
        if entry is None:
            raise RuntimeError('Stale clipboard selection')
        if operation == 'delete':
            cliphist(directory, 'delete', entry)
            return
        data = cliphist(directory, 'decode', entry)
    mime = content_type(data)
    if operation == 'copy' and mime:
        run(['wl-copy', '--type', mime], data=data)
    elif operation == 'thumbnail' and mime in IMAGES:
        # Decode only the first frame with a fixed codec. No disk-backed pixel
        # cache, clipboard bytes in argv, persistent previews or source metadata.
        codec = mime.split('/')[1]
        thumbnail = run(['magick', '-limit', 'disk', '0', '-limit', 'map', '0',
                         '-limit', 'memory', '192MiB', '-limit', 'thread', '1',
                         codec + ':-[0]', '-thumbnail', '144x96>', '-strip', 'png:-'],
                        data=data).stdout
        return 'data:image/png;base64,' + base64.b64encode(thumbnail).decode('ascii')
    else:
        raise RuntimeError('Invalid clipboard operation')


def clear(confirmed):
    if confirmed:
        directory = runtime_dir()
        with locked(directory):
            (directory / 'db').unlink(missing_ok=True)


def watch():
    directory = runtime_dir()
    with locked(directory):
        marker = directory / 'skip-first'
        fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        os.close(fd)
    os.execvpe('wl-paste', ['wl-paste', '--watch',
                          sys.executable, str(Path(__file__).resolve()), 'store'], child_env())


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('watch', 'store', 'list'):
        commands.add_parser(name)
    for name in ('copy', 'delete', 'thumbnail'):
        commands.add_parser(name).add_argument('token')
    commands.add_parser('clear').add_argument('--confirm', action='store_true', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.command == 'list':
            print(json.dumps(list_entries()))
        elif args.command == 'clear':
            clear(args.confirm)
        elif args.command == 'watch':
            watch()
        elif args.command == 'store':
            store()
        else:
            output = select(args.command, args.token)
            if output:
                print(output)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        print('Clipboard operation failed. Check runtime permissions and dependencies.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
