"""On-demand wallpaper colors. Preview and Apply share a cache. No sampling on login."""
import colorsys
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

SAGE = dict(background="151b21", surface="1e2730", hover="2a3741", selected="263e3c",
            border="34434d", text="d3dce2", muted="8d9da8", accent="add7c7")


def contrast(a, b):
    def luminance(color):
        channels = (x / 255 for x in bytes.fromhex(color))
        linear = (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in channels)
        return sum(x * weight for x, weight in zip(linear, (.2126, .7152, .0722)))
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


def sample(image):
    # Pipe the file as bytes so brackets and percent escapes in names are literal.
    with image.open('rb') as source:
        pixels = subprocess.run(
            ['magick', '-limit', 'thread', '2', '-[0]', '-thumbnail', '80x80',
             '-colorspace', 'sRGB', '-background', 'black', '-alpha', 'remove',
             '-depth', '8', 'rgb:-'], stdin=source, capture_output=True,
            timeout=12, check=True).stdout
    if not pixels or len(pixels) % 3:
        raise ValueError('Invalid thumbnail')
    return list(zip(*[iter(pixels)] * 3))


def readable(accent):
    return (contrast(accent, '000000') >= 7
            and contrast(accent, '262626') >= 4.5
            and contrast(accent, dynamic(accent)['selected']) >= 4.5)


def choose(pixels):
    # Pool neighboring hues, discounting shadows, highlights and low chroma.
    buckets = [0.] * 24
    offsets = [0.] * 24
    for rgb in pixels:
        chroma = (max(rgb) - min(rgb)) / 255
        if chroma < .055:
            continue
        h, light, _ = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
        weight = chroma * (1 - abs(2 * light - 1))
        position = h * 24
        bucket = round(position) % 24
        buckets[bucket] += weight
        offsets[bucket] += (position - round(position)) * weight
    if not pixels or sum(buckets) < len(pixels) * .004:
        return 'c5c5c5'
    winner = max(range(24), key=lambda i: 2 * buckets[i] + buckets[i-1] + buckets[(i+1) % 24])
    # Average the winning neighborhood relative to its center so red wraps at 360°.
    total = shift = 0.
    for distance, multiplier in ((-1, 1), (0, 2), (1, 1)):
        index = (winner + distance) % 24
        total += multiplier * buckets[index]
        shift += multiplier * (offsets[index] + distance * buckets[index])
    hue = ((winner + shift / total) / 24) % 1
    saturation = min(.60, .35 + sum(buckets) / len(pixels))
    for light in range(72, 96, 2):
        accent = bytes(round(x * 255) for x in colorsys.hls_to_rgb(hue, light / 100, saturation)).hex()
        if readable(accent):
            return accent
    return 'c5c5c5'


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        try:
            out.write(data)
            out.close()
            if path.exists():
                os.chmod(out.name, path.stat().st_mode & 0o777)
            os.replace(out.name, path)
        finally:
            Path(out.name).unlink(missing_ok=True)


def extract(home, image):
    stat = image.stat()
    key = f'v2:{image}:{stat.st_size}:{stat.st_mtime_ns}'
    cache = home / '.cache/minimal-shell/palettes' / hashlib.sha256(os.fsencode(key)).hexdigest()
    try:
        accent = cache.read_text()
        if re.fullmatch('[a-f0-9]{6}', accent) and readable(accent):
            return accent
    except (OSError, UnicodeError):
        pass
    try:
        accent = choose(sample(image))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    try:
        write(cache, accent.encode())
    except OSError:
        pass  # A read-only cache should not prevent applying a usable palette.
    return accent


CONFIG = Path(__file__).resolve().parents[1] / 'config'
TARGETS = ('fastfetch/config.jsonc', 'fuzzel/fuzzel.ini', 'hypr/hyprlock.conf', 'hypr/minimal-theme.lua',
           'gtk-3.0/gtk.css', 'gtk-4.0/gtk.css', 'foot/minimal-slate.ini',
           'mpv/mpv.conf', 'mpv/script-opts/osc.conf',
           'qt5ct/colors/minimal-slate.conf', 'qt6ct/colors/minimal-slate.conf',
           'zsh/minimal-prompt.zsh')
STATE = '.local/state/minimal-shell/palette.json'


def dynamic(accent):
    if not re.fullmatch('[0-9a-f]{6}', accent):
        raise ValueError('Invalid accent')
    selected = bytes(round(channel * .21) for channel in bytes.fromhex(accent)).hex()
    return dict(background='000000', surface='0d0d0d', hover='191919', selected=selected,
                border='262626', text='e5e5e5', muted='999999', accent=accent)


def current(home):
    try:
        colors = json.loads((home / STATE).read_bytes())
        if colors == SAGE or colors == dynamic(colors['accent']):
            return colors
    except (OSError, KeyError, ValueError, TypeError):
        pass
    return SAGE


def render(name, colors, *, template=None):
    source = (template or CONFIG / name).read_text()
    if colors == SAGE or name not in TARGETS:
        return source.encode()
    # Substitute once, including Qt's AARRGGBB and Hyprland's RRGGBBAA.
    substitutions = {v: colors[k] for k, v in SAGE.items()}
    substitutions.update({'10151a': '000000', '596b78': '747474'})
    if name == 'fastfetch/config.jsonc':
        def ansi(value):
            return '38;2;' + ';'.join(map(str, bytes.fromhex(value)))
        substitutions = {ansi(old): ansi(new) for old, new in substitutions.items()}
    return re.sub('|'.join(substitutions), lambda m: substitutions[m[0]], source).encode()


PAPIRUS = Path('/usr/share/icons/Papirus-Dark')
ICON_ROOT = '.local/share/icons/Papirus-Dark'
FOLDERS = {'folder', 'user-home', 'user-desktop', 'desktop', 'inode-directory',
           'gtk-directory', 'folder-open', 'folder-remote', 'folder-saved-search'}
for kind in ('desktop documents download downloads music pictures public publicshare '
             'templates videos home recent projects cloud').split():
    FOLDERS.update((f'folder-{kind}', f'folder-{kind}-open'))


def folder_colors(colors):
    accent = colors['accent']
    back = '577f77' if colors == SAGE else bytes(
        round(channel * .60) for channel in bytes.fromhex(accent)).hex()
    return {'#5294e2': '#' + accent, '#4877b1': '#' + back,
            '#1d344f': '#' + colors['selected'], '#e4e4e4': '#' + colors['text'],
            '#dfdfdf': '#' + accent}


def folder_changes(root, previous, colors):
    """Only replace known Papirus artwork generated by this desktop."""
    if root.is_symlink():
        return {}
    changes = {}
    old, sage, new = map(folder_colors, (previous, SAGE, colors))
    pattern = re.compile('|'.join(sage))

    def render_svg(svg, replacements):
        return pattern.sub(lambda m: replacements[m[0]], svg).encode()

    for source in PAPIRUS.glob('[0-9]*x*/places'):
        dest = root / source.relative_to(PAPIRUS)
        if dest.parent.is_symlink() or dest.is_symlink():
            continue
        for name in FOLDERS:
            original = source / (name + '.svg')
            target = dest / original.name
            if not original.is_file() or target.is_symlink():
                continue
            svg = original.read_text()
            if '#5294e2' not in svg and '#dfdfdf' not in svg:
                continue
            after = render_svg(svg, new)
            before = target.read_bytes() if target.exists() else None
            if before == after:
                continue
            if before is not None and before not in (render_svg(svg, old), render_svg(svg, sage)):
                continue
            changes[target] = (before, after)
    return changes


GTK_STUB = b'/* Minimal Slate colors follow the active GTK theme. */\n'
GTK_NAMES = ('gtk-3.0/gtk.css', 'gtk-4.0/gtk.css')


def live_gtk(home):
    path = home / '.config' / GTK_NAMES[0]
    return path.is_file() and path.read_bytes() == GTK_STUB


def gtk_files(colors):
    files = {}
    for name in GTK_NAMES:
        files['.config/' + name] = GTK_STUB
        css = render(name, colors)
        if name.startswith('gtk-3'):
            css = b'@import url("file:///usr/share/themes/Breeze-Dark/gtk-3.0/gtk.css");\n' + css
        for slot in ('A', 'B'):
            path = f'.local/share/themes/Minimal-Slate-{slot}/{name}'
            files[path] = css
            files[path.replace('gtk.css', 'gtk-dark.css')] = css
    return files


def themed_files(colors, live):
    files = {'.config/' + name: render(name, colors) for name in TARGETS
             if not live or name not in GTK_NAMES}
    if live:
        files.update(gtk_files(colors))
    return files


LOCK = '.config/hypr/hyprlock.conf'
MASK = CONFIG.parent / 'integration/sddm-minimal-slate/ridgeline.png'


def cache_lock(home, colors):
    """Keep a single atomic, optional background. Hyprlock falls back to black."""
    image = home / '.local/state/minimal-shell/ridgeline.png'
    accent = colors['accent']
    try:
        if image.is_symlink() or not image.parent.resolve().is_relative_to(home.resolve()):
            return
        # Keep the key in the same PNG as the pixels, even across interrupted writes.
        marker = b'tEXtRidgeline\0'
        if image.exists():
            if not image.is_file() or image.stat().st_size > 8 * 1024 * 1024:
                return
            data = image.read_bytes()
            if marker not in data:
                return  # Preserve unrelated local files.
            if marker + accent.encode() in data and image.stat().st_mtime_ns >= MASK.stat().st_mtime_ns:
                return
        with MASK.open('rb') as source:
            data = subprocess.run(
                ['magick', '-limit', 'thread', '2', 'png:-', '-colorspace', 'sRGB',
                 '-background', '#' + accent, '-alpha', 'remove', '-alpha', 'off',
                 '-strip', '-define', 'png:include-chunk=tEXt', '-set', 'Ridgeline', accent,
                 '-depth', '8', 'png:-'], stdin=source, capture_output=True,
                check=True, timeout=12).stdout
        if data.startswith(b'\x89PNG'):
            write(image, data)
    except (OSError, subprocess.SubprocessError):
        pass


def ember_lock(colors):
    return render('hypr/hyprlock.conf', colors, template=Path(__file__).with_name('ember-hyprlock.conf'))


def previous_ember_file(name, generated, colors):
    """Reconstruct the previous release from generated bytes, never from user files."""
    if name == LOCK:
        return ember_lock(colors).replace('●  $TIME12'.encode(), b'$TIME12')
    if name == '.config/fuzzel/fuzzel.ini':
        source = generated.decode()
        source = source.replace('horizontal-pad=22', 'horizontal-pad=20')
        source = source.replace('vertical-pad=18', 'vertical-pad=16')
        source = source.replace('line-height=38', 'line-height=34')
        source = source.replace('selection-radius=8', 'selection-radius=6')
        return source.replace(
            f"selection={colors['accent']}ff\nselection-text=000000ff\nselection-match={colors['selected']}ff",
            f"selection={colors['selected']}ff\nselection-text={colors['accent']}ff\nselection-match={colors['text']}ff"
        ).encode()
    if name.endswith(('/gtk-3.0/gtk.css', '/gtk-3.0/gtk-dark.css')):
        source = generated.decode()
        source = source.replace('padding: 6px 8px;', 'padding: 4px 6px;')
        source = source.replace('min-height: 32px;', 'min-height: 28px;')
        source = source.replace('vertical-separator: 8;', 'vertical-separator: 6;')
        source = source.replace('padding: 4px 10px;', 'padding: 3px 8px;')
        return source.replace(
            '/* Thunar tints selected icons with the active background. */\n'
            '.thunar .standard-view .view:active {\n'
            f"    background-color: #{colors['accent']};\n"
            '}\n\n', ''
        ).encode()
    return None


RECEIPT = '.local/state/minimal-slate/installation.json'


def install(home, colors, *, folders_only=False):
    record = home / RECEIPT
    owned = None
    if record.exists():
        try:
            owned = json.loads(record.read_text())['files']
            if not isinstance(owned, dict):
                raise ValueError('Missing file map')
        except (KeyError, TypeError, ValueError) as error:
            # Wallpaper apply handles RuntimeError by restoring the previous selection.
            raise RuntimeError(f'Invalid installation record: {record}') from error
    previous = current(home)
    changes = {}
    if not folders_only:
        live = live_gtk(home)
        old = themed_files(previous, live)
        sage = themed_files(SAGE, live)
        for name, after in themed_files(colors, live).items():
            if owned is not None and name not in owned:
                continue
            path = home / name
            if path.is_symlink():
                raise RuntimeError(f'Preserving linked file: {name}')
            if not path.exists() and not (live and name.startswith('.local/share/themes/')):
                continue
            before = path.read_bytes() if path.exists() else None
            if before == after:
                continue
            accepted = [old[name], sage[name]]
            if name == LOCK:
                accepted.extend((ember_lock(previous), ember_lock(SAGE)))
            if name == '.config/foot/minimal-slate.ini':
                # Upgrade only the previous generated prompt color, preserving custom files.
                for data, scheme in ((old[name], previous), (sage[name], SAGE)):
                    former = '596b78' if scheme == SAGE else '747474'
                    accepted.append(data.replace(b'bright0=' + scheme['muted'].encode(),
                                                 b'bright0=' + former.encode()))
            if name == '.config/zsh/minimal-prompt.zsh':
                # Before indexed terminal colors, the file ended after the truecolor assignment.
                accepted += [data.split(b'  if [[ $TERM == foot')[0] + b'fi\n'
                             for data in accepted]
            if before is not None and before not in accepted:
                if before not in (previous_ember_file(name, old[name], previous),
                                  previous_ember_file(name, sage[name], SAGE)):
                    raise RuntimeError(f'Preserving local edits in {name}. Check your theme files.')
            changes[path] = (before, after)

    icons = home / ICON_ROOT
    folders = {}
    if folders_only or (icons.is_dir() and colors != previous):
        folders = folder_changes(icons, previous, colors)
        if owned is not None:
            folders = {p: v for p, v in folders.items() if str(p.relative_to(home)) in owned}
        changes.update(folders)

    # Publish shell colors last. If a write fails, restore files already changed.
    done = []
    try:
        for path, (before, after) in changes.items():
            write(path, after)
            done.append((path, before))
        if folders:
            # GTK checks the theme directory timestamp to invalidate cached icons.
            os.utime(icons, None)
        if folders_only:
            return set(changes)
        data = json.dumps(colors, indent=2).encode() + b'\n'
        state = home / STATE
        if not state.is_file() or state.read_bytes() != data:
            write(state, data)
    except OSError:
        for path, before in reversed(done):
            if before is None:
                path.unlink(missing_ok=True)
            else:
                write(path, before)
        raise
    if (owned is None or LOCK in owned) and (home / LOCK).is_file():
        cache_lock(home, colors)
    return set(changes)
