#!/usr/bin/env python3
"""Back up and install desktop essentials. Does not reload, lock or restart sessions."""
from datetime import datetime
from pathlib import Path
import json
import shutil

SOURCE = Path(__file__).resolve().parent
INCLUDE = 'dofile(os.getenv("HOME") .. "/.config/hypr/minimal-scrolling.lua")'
PROMPT_INCLUDE = '[[ -r "$HOME/.config/zsh/minimal-prompt.zsh" ]] && source "$HOME/.config/zsh/minimal-prompt.zsh"'
REMOVED = [
    'hl.bind(mainMod .. " + left",  hl.dsp.focus({ direction = "left" }))',
    'hl.bind(mainMod .. " + right", hl.dsp.focus({ direction = "right" }))',
    'hl.bind(mainMod .. " + J", hl.dsp.layout("togglesplit"))    -- dwindle only',
]


def apply(home=Path.home()):
    hypr = home / '.config/hypr/hyprland.lua'
    original = hypr.read_text()
    updated = original
    modular = 'dofile(dir .. "settings.lua")' in original
    if not modular and INCLUDE not in original:
        if any(updated.count(line) != 1 for line in REMOVED):
            raise RuntimeError('Unknown horizontal focus/split bindings. No files changed.')
        for line in REMOVED:
            updated = updated.replace(line, '-- Replaced by minimal-scrolling.lua')
        updated += '\n-- Native scrolling layout and its non-conflicting controls.\n' + INCLUDE + '\n'
        updated += 'hl.bind("SUPER + L", hl.dsp.exec_cmd("$HOME/.local/bin/minimal-lock"))\n'
    # Include the palette only, preserving any future personal Foot options.
    foot = home / '.config/foot/foot.ini'
    foot_before = foot.read_text() if foot.exists() else (SOURCE.parent / 'config/foot/foot.ini').read_text()
    foot_include = 'include=~/.config/foot/minimal-slate.ini'
    foot_after = foot_before
    if foot_include not in foot_before.splitlines():
        foot_after += '\n[main]\n' + foot_include + '\n'
    targets = {
        home / '.config/hypr/hypridle.conf': (SOURCE / 'hypridle.conf').read_bytes(),
        home / '.local/bin/minimal-lock': (SOURCE / 'minimal-lock').read_bytes(),
        home / '.config/foot/minimal-slate.ini': (SOURCE.parent / 'config/foot/minimal-slate.ini').read_bytes(),
        foot: foot_after.encode(),
        hypr: updated.encode(),
    }
    if not modular:
        targets[home / '.config/hypr/minimal-scrolling.lua'] = (SOURCE / 'scrolling.lua').read_bytes()
    zshrc = home / '.zshrc'
    if zshrc.is_file():
        # Keep the managed Conda block untouched so it can prefix the new prompt.
        rc = zshrc.read_bytes()
        if PROMPT_INCLUDE.encode() not in rc.splitlines():
            before, marker, after = rc.partition(b'# >>> conda initialize >>>')
            if before and not before.endswith(b'\n'):
                before += b'\n'
            rc = before + PROMPT_INCLUDE.encode() + b'\n\n' + marker + after
        targets[home / '.config/zsh/minimal-prompt.zsh'] = (SOURCE / 'minimal-prompt.zsh').read_bytes()
        targets[zshrc] = rc
    backup = home / ('minimal-desktop-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(mode=0o700)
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
        if target.exists() and target.read_bytes() == data:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (home / '.local/bin/minimal-lock').chmod(0o755)
    print(f'Applied scrolling, idle and terminal configuration. Backup: {backup}')
    return backup


if __name__ == '__main__':
    apply()
