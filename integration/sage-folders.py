"""Install local Papirus-Dark folder overrides from the installed Papirus SVGs."""
from pathlib import Path

source = Path('/usr/share/icons/Papirus-Dark')
target = Path.home() / '.local/share/icons/Papirus-Dark'
colors = {'#5294e2': '#add7c7', '#4877b1': '#577f77', '#1d344f': '#263e3c',
          '#e4e4e4': '#d3dce2', '#dfdfdf': '#add7c7'}
names = ['folder', 'user-home', 'user-desktop', 'desktop', 'inode-directory',
         'gtk-directory', 'folder-open', 'folder-remote', 'folder-saved-search']
for kind in 'desktop documents download downloads music pictures public publicshare templates videos home recent projects cloud'.split():
    names.extend(['folder-' + kind, 'folder-' + kind + '-open'])

for size in source.glob('[0-9]*x*/places'):
    for name in names:
        icon = size / (name + '.svg')
        if not icon.is_file():
            continue
        svg = icon.read_text()
        for old, new in colors.items():
            svg = svg.replace(old, new)
        if '#add7c7' not in svg:
            continue
        out = target / icon.relative_to(source)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and out.read_text() != svg:
            raise FileExistsError(out)
        out.write_text(svg)
