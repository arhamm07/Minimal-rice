#!/usr/bin/env python3
"""Install static app themes and replace only Hyprland's stock appearance block.

No packages, monitor changes, session restart, or automatic compositor reload.
"""
from datetime import datetime
from pathlib import Path
import json
import shutil

SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
START = '-- Refer to https://wiki.hypr.land/configuring/core/config-options/'
END = '-- Ref https://wiki.hypr.land/configuring/core/rules/workspace-rules/'
INCLUDE = 'dofile(os.getenv("HOME") .. "/.config/hypr/minimal-theme.lua")'


def apply(home=HOME):
    config = home / '.config'
    hypr = config / 'hypr/hyprland.lua'
    original = hypr.read_text()
    if INCLUDE in original or 'dofile(dir .. "minimal-theme.lua")' in original:
        updated = original
    else:
        if original.count(START) != 1 or original.count(END) != 1:
            raise RuntimeError('Unknown Hyprland appearance layout. No files changed.')
        start, end = original.index(START), original.index(END)
        if start >= end:
            raise RuntimeError('Invalid appearance markers. No files changed.')
        updated = original[:start] + '-- Minimal slate/sage colors and short non-spring transitions.\n' + INCLUDE + '\n\n' + original[end:]
    targets = {
        config / 'fuzzel/fuzzel.ini': (SOURCE / 'fuzzel.ini').read_bytes(),
        config / 'gtk-3.0/gtk.css': (SOURCE / 'thunar-gtk.css').read_bytes(),
        config / 'xfce4/xfconf/xfce-perchannel-xml/thunar.xml': (SOURCE / 'thunar.xml').read_bytes(),
        config / 'hypr/minimal-theme.lua': (SOURCE / 'hyprland-theme.lua').read_bytes(),
        hypr: updated.encode(),
    }
    if (home / ".local/share/themes/Minimal-Slate-A/gtk-3.0/gtk.css").is_file():
        targets.pop(config / "gtk-3.0/gtk.css")
    backup = home / ('minimal-app-theme-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir()
    manifest = {}
    for target in targets:
        relative = str(target.relative_to(home))
        manifest[relative] = target.exists()
        if target.exists():
            dest = backup / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, dest)
    (backup / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    for target, data in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f'Applied Fuzzel, Thunar and Hyprland themes. Backup: {backup}')
    print('Reload compositor safely with: hyprctl reload config-only')
    return backup


if __name__ == '__main__':
    apply()
