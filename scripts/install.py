"""Preview or install Minimal Slate for the current Arch user."""
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
from scripts import palette, restore

REQUIRED = """python hyprland hypridle hyprlock uwsm foot fuzzel thunar zip hyprpolkitagent
xdg-desktop-portal-gtk xdg-desktop-portal-hyprland wl-clipboard libnotify
xdg-utils grim slurp python-gobject python-cairo gtk3 swaybg imagemagick playerctl wireplumber pipewire
brightnessctl bluez bluez-utils networkmanager upower ttf-jetbrains-mono-nerd
papirus-icon-theme breeze-gtk qt5ct qt6ct dconf gsettings-desktop-schemas
adwaita-icon-theme blueman network-manager-applet nm-connection-editor""".split()
APPS = {
    'swayimg': ('swayimg',), 'mpv': ('mpv',), 'kooha': ('kooha', 'gst-plugins-ugly'),
    'clipboard': ('cliphist',), 'archive': ('thunar-archive-plugin', 'file-roller'),
    'fastfetch': ('fastfetch',), 'zsh': ('zsh',), 'ty': ('ty',),
}
OPTIONAL = {
    'mpv': ('.config/mpv/',), 'fastfetch': ('.config/fastfetch/',),
    'zsh': ('.config/zsh/', '.zshrc'),
    'clipboard': ('.config/systemd/user/minimal-clipboard.service',),
}
WRAPPER = b'#!/bin/sh\nexec /usr/bin/qs "$@"\n'
SCHEMA = 'org.gnome.desktop.interface'


def local_runtime(home):
    path = home / '.local/bin/qs'
    if not path.is_file() or not os.access(path, os.X_OK):
        return False
    return path.stat().st_size != len(WRAPPER) or path.read_bytes() != WRAPPER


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


def keybinds(apps):
    data = (ROOT/'config/hypr/keybinds.lua').read_bytes()
    for app in ('kooha', 'clipboard'):
        if app in apps:
            data += (ROOT/'integration'/(app+'.lua')).read_bytes()
    return data


def profile(home, apps=()):
    files = restore.snapshot(home, live=True)
    colors = palette.current(home)
    for app, prefixes in OPTIONAL.items():
        if app not in apps:
            files = {k: v for k, v in files.items() if not k.startswith(prefixes)}
    files['.config/hypr/keybinds.lua'] = keybinds(apps)
    if (home/'.config/hypr/monitors.lua').exists():
        files.pop('.config/hypr/monitors.lua')
    if not local_runtime(home):
        files['.local/bin/qs'] = WRAPPER
    rc = home/'.zshrc'
    if 'zsh' in apps and not rc.exists() and not rc.is_symlink():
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


if __name__ == "__main__":
    from scripts.lifecycle import cli
    cli(["install", *sys.argv[1:]])
