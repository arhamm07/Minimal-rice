"""Preview or install Minimal Slate for the current Arch user."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
from scripts import palette, restore

REQUIRED = """python hyprland hypridle hyprlock uwsm kitty fuzzel thunar zip hyprpolkitagent
xdg-desktop-portal-gtk xdg-desktop-portal-hyprland wl-clipboard libnotify
xdg-utils grim slurp python-gobject gtk3 swaybg imagemagick playerctl wireplumber pipewire
brightnessctl bluez bluez-utils networkmanager upower ttf-jetbrains-mono-nerd
papirus-icon-theme breeze-gtk qt5ct qt6ct dconf gsettings-desktop-schemas
adwaita-icon-theme""".split()
PORTABLE = b'hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })\n'
WRAPPER = b'#!/bin/sh\nexec /usr/bin/qs "$@"\n'
SCHEMA = 'org.gnome.desktop.interface'


def local_runtime(home):
    path = home / '.local/bin/qs'
    if not path.is_file() or not os.access(path, os.X_OK):
        return False
    return path.stat().st_size != len(WRAPPER) or path.read_bytes() != WRAPPER


def dependencies(home, apply):
    packages = REQUIRED.copy()
    if not local_runtime(home):
        packages.append('quickshell')
    print('Required:', *packages)
    print('Optional: ddcutil, zsh, fastfetch, thunar-archive-plugin, file-roller, Bibata-Modern-Ice,'
          ' nm-connection-editor, cliphist, a default PNG viewer for Open.')
    print('Personal launcher bindings are in config/hypr/keybinds.lua. Review them before use.')
    result = subprocess.run(['pacman', '-T', *packages], text=True, capture_output=True)
    if result.returncode not in (0, 127):
        raise RuntimeError(result.stderr or 'Could not query pacman')
    if result.stdout.strip():
        print('Missing packages. Install with sudo pacman -S --needed', *result.stdout.split())
        if apply:
            raise RuntimeError('Install the missing packages first.')
    elif apply:
        binary = home/'.local/bin/qs' if local_runtime(home) else Path('/usr/bin/qs')
        subprocess.run([str(binary), '--version'], check=True, timeout=8)


def cursor(home):
    for root in (home/'.local/share/icons', home/'.icons', Path('/usr/share/icons')):
        if (root/'Bibata-Modern-Ice/cursors').is_dir():
            return 'Bibata-Modern-Ice'
    return 'Adwaita'


def zip_files(home):
    """Merge missing ZIP actions without replacing other Thunar commands."""
    actions = '.config/Thunar/uca.xml'
    helper = '.local/bin/thunar-extract-zip'
    path = home/actions
    if path.is_symlink() or (home/helper).is_symlink():
        raise ValueError('Preserving linked Thunar actions or ZIP helper.')
    original = path.read_bytes() if path.exists() else b'<actions/>'
    try:
        parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
        root = ET.fromstring(original, parser=parser)
    except ET.ParseError as error:
        raise ValueError(f'Cannot merge Thunar actions: {error}') from error
    if root.tag != 'actions':
        raise ValueError('Unexpected Thunar actions file.')
    names = {node.findtext('name') for node in root.findall('action')}
    ids = {node.findtext('unique-id') for node in root.findall('action')}
    source = ROOT/'integration'
    added = False
    for node in ET.parse(source/'thunar-zip-actions.xml').findall('action'):
        if node.findtext('name') in names or node.findtext('unique-id') in ids:
            continue
        root.append(node)
        added = True
    if added:
        ET.indent(root)
        original = ET.tostring(root, encoding='utf-8') + b'\n'
    files = {actions: original}
    if any('thunar-extract-zip' in (node.text or '') for node in root.findall('action/command')):
        files[helper] = (source/'thunar-extract-zip').read_bytes()
    return files


def profile(home, dock=False):
    files = restore.snapshot(home, live=True)
    colors = palette.current(home)
    if not dock:
        files['.config/hypr/monitors.lua'] = PORTABLE
    if not local_runtime(home):
        files['.local/bin/qs'] = WRAPPER
    rc = home/'.zshrc'
    if not rc.exists() and not rc.is_symlink():
        files['.zshrc'] = b'source "$HOME/.config/zsh/minimal-prompt.zsh"\n'
    for name, data in files.items():
        if b'Bibata-Modern-Ice' in data:
            files[name] = data.replace(b'Bibata-Modern-Ice', cursor(home).encode())
    files.update(zip_files(home))
    icons = home / palette.ICON_ROOT
    if icons.is_symlink():
        raise RuntimeError('Preserving linked Papirus-Dark directory')
    for path, (_, data) in palette.folder_changes(icons, colors, colors).items():
        files[str(path.relative_to(home))] = data
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Write files and enable user services for next login')
    parser.add_argument('--replace', action='store_true', help='Allow backed-up replacements')
    parser.add_argument('--dock', action='store_true', help='Use the original HDMI-A-1 and eDP-1 layout')
    args = parser.parse_args()
    home = Path.home()
    if args.apply and (os.geteuid() == 0 or ROOT != (home/'.config/quickshell/minimal').resolve()):
        raise RuntimeError('Apply as your normal user from ~/.config/quickshell/minimal.')
    dependencies(home, args.apply)
    files = profile(home, args.dock)
    print('Display layout:', 'HDMI-A-1 + eDP-1' if args.dock else 'automatic')
    settings = {'gtk-theme': 'Minimal-Slate-A', 'color-scheme': 'prefer-dark',
                'icon-theme': 'Papirus-Dark', 'cursor-theme': cursor(home),
                'font-name': 'JetBrainsMono Nerd Font 10', 'monospace-font-name': 'JetBrainsMono Nerd Font 11'}
    print('Desktop preferences:', settings)
    units = ['minimal-shell.service', 'hypridle.service', 'hyprpolkitagent.service']
    print('Enable at next graphical login:', *units)
    if args.apply:
        subprocess.run(['systemctl', '--user', 'show-environment'], stdout=subprocess.DEVNULL, check=True)
        for key in settings:
            old = subprocess.check_output(['gsettings', 'get', SCHEMA, key], text=True)
            print('Previous', key, old.strip())
    restore.apply_files(home, files, args.apply, replace_existing=args.replace)
    if args.apply:
        for key, value in settings.items():
            subprocess.run(['gsettings', 'set', SCHEMA, key, value], check=True)
        subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
        subprocess.run(['systemctl', '--user', 'enable', *units], check=True)
        print('Choose Hyprland (UWSM) next login. Put images in ~/Pictures/Wallpapers and press Super+Shift+W.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
