#!/usr/bin/env python3
"""Install only the reviewed local SDDM theme and theme-selection override.
Run with pkexec. Does not restart SDDM, change PAM, sessions or autologin.
"""
from pathlib import Path
import os
import shutil
import time

if os.geteuid() != 0:
    raise SystemExit('Administrator authorization is required.')
source = Path('/home/arhamm/.config/quickshell/minimal/integration')
theme = Path('/usr/share/sddm/themes/minimal-slate')
config = Path('/etc/sddm.conf.d/90-minimal-slate.conf')
allowed = ['ridgeline.png', 'Main.qml', 'metadata.desktop', 'theme.conf']
assert all((source/'sddm-minimal-slate'/name).is_file() and not (source/'sddm-minimal-slate'/name).is_symlink() for name in allowed)
backup = Path('/var/lib/minimal-slate-backups')/time.strftime('%Y%m%d-%H%M%S')
backup.mkdir(parents=True, mode=0o700)
if theme.exists():
    shutil.copytree(theme,backup/'theme',symlinks=True)
if config.exists():
    shutil.copy2(config,backup/'90-minimal-slate.conf')
for extra in ['/etc/sddm.conf']:
    p=Path(extra)
    if p.is_file():shutil.copy2(p,backup/p.name)
theme.mkdir(parents=True,exist_ok=True)
for name in allowed:
    target=theme/name
    if target.is_symlink():
        raise SystemExit(f"Preserving symlink: {target}")
    shutil.copyfile(source/'sddm-minimal-slate'/name,target)
    target.chmod(0o644)
    os.chown(target,0,0)
theme.chmod(0o755)
os.chown(theme,0,0)
config.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(source/'90-minimal-slate.conf',config)
config.chmod(0o644)
os.chown(config,0,0)
print('Installed Minimal Slate SDDM theme. No session restart performed.')
print('Root backup:',backup)
print('Rollback: remove /etc/sddm.conf.d/90-minimal-slate.conf, or restore its previous copy from backup if one existed.')
