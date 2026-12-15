#!/usr/bin/env python3
"""Best-effort private, text-only clipboard history for a Wayland session.

Opt-in: `watch` replaces this process with wl-paste. `store` is its callback.
`pick` searches history using fuzzel, then copies only the chosen entry.
`clear` asks for confirmation and clears history, NOT the current clipboard.
The first watch callback is dropped to avoid capturing an existing selection.
If no initial callback arrives, the first new copy is conservatively skipped.

History lives only under XDG_RUNTIME_DIR (never ~/.cache), with 0700/0600
permissions, 100 entries, 64 KiB per entry, and a 16 MiB database ceiling.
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
    return subprocess.run(args, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True,
                          timeout=timeout, env=child_env())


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
    if os.environ.get('CLIPBOARD_STATE') != 'data':
        return False
    try:
        types = run(['wl-paste', '--list-types']).stdout.decode('utf-8').splitlines()
        if any(value.strip().casefold() == 'x-kde-passwordmanagerhint' for value in types):
            return False
        if not any(value.casefold().startswith('text/') for value in types):
            return False
        focus = json.loads(run(['hyprctl', '-j', 'activewindow']).stdout)
        classes = [focus.get('class'), focus.get('initialClass')]
        if not any(isinstance(value, str) and value.strip() for value in classes):
            return False
        return not any(denied in value.casefold() for value in classes
                       if isinstance(value, str) for denied in PASSWORD_CLASSES)
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return False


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
    if not safe_source():
        return
    data = (stream if stream is not None else sys.stdin.buffer).read(MAX_ENTRY_BYTES + 1)
    if not data or len(data) > MAX_ENTRY_BYTES or b'\0' in data:
        return
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        return
    # Reduce (but cannot eliminate) the focus/selection race during delivery.
    if not safe_source():
        return
    directory = runtime_dir()
    with locked(directory):
        cliphist(directory, 'store', data)


# Fuzzel 1.15.0 aborts on the direct --cache and --namespace flags.
PICKER = ['fuzzel', '--dmenu', '--override=cache=/dev/null',
          '--override=namespace=minimal-clipboard']


def choose(lines, prompt, *, allow_delete=False):
    if not lines:
        return None
    args = [*PICKER, '--index', '--prompt', prompt]
    if allow_delete:
        args.extend(['--override=key-bindings.expunge=none',
                     '--override=key-bindings.custom-1=Shift+Delete',
                     '--override=placeholder=Filter · Shift+Del removes'])
    else:
        args.append('--override=placeholder=Filter entries')
    delete = False
    try:
        output = run(args, data=b'\n'.join(lines) + b'\n', timeout=None).stdout
    except subprocess.CalledProcessError as error:
        # Fuzzel custom-1 returns 10 with the selected index on stdout.
        if not allow_delete or error.returncode != 10 or not error.stdout:
            raise
        output = error.stdout
        delete = True
    try:
        index = int(output.strip())
    except ValueError:
        return None
    if not 0 <= index < len(lines):
        return None
    return (index, delete) if allow_delete else index


def pick():
    directory = runtime_dir()
    with locked(directory):
        entries = (cliphist(directory, 'list').splitlines()
                   if (directory / 'db').exists() else [])
    if not entries:
        run([*PICKER, '--override=placeholder=""', '--prompt-only=Clipboard is empty'],
            data=b'', timeout=None)
        return
    selection = choose(entries, 'Clipboard > ', allow_delete=True)
    if selection is None:
        return
    index, delete = selection
    # Compare full preview too, so clear + new ID reuse cannot select a new item.
    with locked(directory):
        if not (directory / 'db').exists():
            return
        if entries[index] not in cliphist(directory, 'list').splitlines():
            return
        if delete:
            cliphist(directory, 'delete', entries[index])
            return
        data = cliphist(directory, 'decode', entries[index])
    if data and len(data) <= MAX_ENTRY_BYTES:
        run(['wl-copy', '--type', 'text/plain;charset=utf-8'], data=data)


def clear():
    if choose([b'Cancel', b'Clear clipboard history'], 'Clear history? > ') != 1:
        return
    directory = runtime_dir()
    with locked(directory):
        # Deleting the private database also reclaims free pages. Do not clear
        # the current clipboard: that is independent of history retention.
        (directory / 'db').unlink(missing_ok=True)


def watch():
    directory = runtime_dir()
    with locked(directory):
        marker = directory / 'skip-first'
        fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        os.close(fd)
    os.execvpe('wl-paste', ['wl-paste', '--type', 'text', '--watch',
                          sys.executable, str(Path(__file__).resolve()), 'store'], child_env())


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('watch', 'store', 'pick', 'clear'))
    args = parser.parse_args()
    os.umask(0o077)
    try:
        globals()[args.command]()
    except subprocess.CalledProcessError as error:
        # fuzzel cancellation is not a failure. Never print subprocess output.
        if error.cmd and error.cmd[0] == 'fuzzel':
            return 0
        print('Clipboard operation failed. No contents were logged.', file=sys.stderr)
        return 1
    except (OSError, RuntimeError, subprocess.SubprocessError):
        print('Clipboard operation failed. Check runtime permissions and dependencies.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
