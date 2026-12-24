"""Install the palette-aware greeter on an existing Minimal Slate setup."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

THEME = Path('/usr/share/sddm/themes/minimal-slate')
BACKUPS = Path('/var/lib/minimal-slate-backups')
SOURCE = Path(__file__).resolve().parent/'sddm-minimal-slate/Main.qml'
TOKEN = re.compile(rb'\[General\]\nMinimalAccent=(sage|[a-f0-9]{6})\n')


def install(uid, accent):
    if uid <= 0 or not re.fullmatch(r'sage|[0-9a-f]{6}', accent):
        raise SystemExit('Expected the desktop user and a valid color.')
    if THEME.resolve() != THEME or THEME.stat().st_uid != 0 or THEME.stat().st_mode & 0o022:
        raise SystemExit('Expected an administrator-owned Minimal Slate theme directory.')
    main = THEME/'Main.qml'
    data = THEME/'theme.conf.user'
    if main.is_symlink() or not main.is_file() or data.is_symlink():
        raise SystemExit('Expected regular theme files.')
    if data.exists() and (not data.is_file() or data.stat().st_size > 64 or not TOKEN.fullmatch(data.read_bytes())):
        raise SystemExit('Preserving custom theme.conf.user.')
    if SOURCE.is_symlink() or not SOURCE.is_file():
        raise SystemExit('Missing local greeter source.')
    source = SOURCE.read_bytes()
    BACKUPS.mkdir(mode=0o700, exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=BACKUPS, prefix='colors-'))
    shutil.copy2(main, backup/main.name)
    if data.exists():
        shutil.copy2(data, backup/data.name)
    print('Login backup:', backup, flush=True)
    with tempfile.TemporaryDirectory(dir=THEME) as directory:
        new = Path(directory)/main.name
        new.write_bytes(source)
        new.chmod(0o644)
        token = Path(directory)/data.name
        token.write_text(f'[General]\nMinimalAccent={accent}\n')
        token.chmod(0o644)
        subprocess.run(['/usr/bin/setfacl', '-m', f'u:{uid}:rw', str(token)], check=True)
        os.replace(token, data)
        os.replace(new, main)


if __name__ == '__main__':
    uid = os.environ.get('PKEXEC_UID') or os.environ.get('SUDO_UID')
    if os.geteuid() != 0 or not uid or len(sys.argv) != 2:
        sys.exit('Run through pkexec or sudo with the current accent.')
    install(int(uid), sys.argv[1])
