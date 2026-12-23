"""On-demand wallpaper colors. No sampling on login or on picker preview."""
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


def choose(pixels):
    # Pool neighboring hues, discounting shadows, highlights and low chroma.
    buckets = [0.] * 24
    for rgb in pixels:
        chroma = (max(rgb) - min(rgb)) / 255
        if chroma < .055:
            continue
        h, light, _ = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
        buckets[round(h * 24) % 24] += chroma * (1 - abs(2 * light - 1))
    if sum(buckets) < len(pixels) * .004:
        return 'c5c5c5'
    winner = max(range(24), key=lambda i: 2 * buckets[i] + buckets[i-1] + buckets[(i+1) % 24])
    saturation = min(.60, .35 + sum(buckets) / len(pixels))
    for light in range(72, 96, 2):
        accent = bytes(round(x * 255) for x in colorsys.hls_to_rgb(winner / 24, light / 100, saturation)).hex()
        if contrast(accent, '262626') >= 4.5 and contrast(accent, '000000') >= 7:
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
    key = f'v1:{image}:{stat.st_size}:{stat.st_mtime_ns}'
    cache = home / '.cache/minimal-shell/palettes' / hashlib.sha256(os.fsencode(key)).hexdigest()
    try:
        accent = cache.read_text()
        if re.fullmatch('[a-f0-9]{6}', accent) and contrast(accent, '262626') >= 4.5:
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
           'gtk-3.0/gtk.css', 'gtk-4.0/gtk.css', 'kitty/minimal-slate.conf',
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


def render(name, colors):
    source = (CONFIG / name).read_text()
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


def install(home, colors):
    previous = current(home)
    changes = {}
    for name in TARGETS:
        path = home / '.config' / name
        if path.is_symlink():
            raise RuntimeError(f'Preserving linked file: {name}')
        if not path.exists():
            continue
        before = path.read_bytes()
        after = render(name, colors)
        if before == after:
            continue
        if before not in (render(name, previous), render(name, SAGE)):
            raise RuntimeError(f'Preserving local edits in {name}. Check your theme files.')
        changes[path] = (before, after)

    # Publish shell colors last. If a write fails, restore files already changed.
    done = []
    try:
        for path, (before, after) in changes.items():
            write(path, after)
            done.append((path, before))
        data = json.dumps(colors, indent=2).encode() + b'\n'
        state = home / STATE
        if not state.is_file() or state.read_bytes() != data:
            write(state, data)
    except OSError:
        for path, before in reversed(done):
            write(path, before)
        raise
    return home / '.config/hypr/minimal-theme.lua' in changes
