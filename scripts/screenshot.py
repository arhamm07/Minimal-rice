#!/usr/bin/env python3
"""On-demand Wayland screenshots. No daemon and no shell command interpolation.

Usage: screenshot.py [--notify] {region,window,display,focused-display}
JSON on stdout describes saved/cancelled/error status. Cancellation exits 0.
A clipboard failure exits 1 but preserves the saved image and reports its path.
"""
import argparse
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

ROOT = Path.home() / 'Pictures' / 'Screenshots'
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'


class Cancelled(Exception):
    """User dismissed the selector or preview."""


def command(args, **kwargs):
    return subprocess.run(args, check=True, stderr=subprocess.PIPE, **kwargs)


def hypr_json(subject):
    result = command(['hyprctl', '-j', subject], stdout=subprocess.PIPE,
                     text=True, timeout=5)
    return json.loads(result.stdout)


def geometry(x, y, width, height):
    if any(type(value) is not int for value in (x, y, width, height)):
        raise ValueError('Screenshot geometry must contain integer coordinates.')
    if width <= 0 or height <= 0:
        raise ValueError('Screenshot selection has no area.')
    return f'{x},{y} {width}x{height}'


def capture_args(mode):
    if mode == 'region':
        result = subprocess.run(['slurp', '-f', '%x,%y %wx%h'],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, check=False)
        if result.returncode == 1 or (result.returncode == 0 and not result.stdout.strip()):
            raise Cancelled()
        result.check_returncode()
        match = re.fullmatch(r'(-?\d+),(-?\d+) (\d+)x(\d+)', result.stdout.strip())
        if not match:
            raise ValueError('Region selector returned invalid geometry.')
        return ['-g', geometry(*(int(value) for value in match.groups()))]
    if mode == 'window':
        window = hypr_json('activewindow')
        if not isinstance(window, dict) or not window or window.get('mapped') is False or window.get('hidden') is True:
            raise ValueError('No visible active window to capture.')
        position, size = window.get('at'), window.get('size')
        if not isinstance(position, list) or len(position) != 2 or not isinstance(size, list) or len(size) != 2:
            raise ValueError('Active window has invalid geometry.')
        return ['-g', geometry(*position, *size)]
    if mode in ('display', 'focused-display'):
        monitors = hypr_json('monitors')
        if not isinstance(monitors, list):
            raise ValueError('Hyprland returned invalid monitor data.')
        focused = [monitor for monitor in monitors if isinstance(monitor, dict)
                   and monitor.get('focused') is True and not monitor.get('disabled', False)]
        if len(focused) != 1:
            raise ValueError('No unique focused display to capture.')
        name = focused[0].get('name')
        if not isinstance(name, str) or not name or '\x00' in name:
            raise ValueError('Focused display has no valid output name.')
        # Let grim handle scale and transform rather than converting physical pixels.
        return ['-o', name]
    raise ValueError('Unknown screenshot mode.')


def png_name(name):
    name = name.strip()
    if name.lower().endswith('.png'):
        name = name[:-4].strip()
    if name in ('', '.', '..') or '/' in name or any(ord(c) < 32 for c in name):
        raise ValueError('Enter a filename without a folder path.')
    if len(os.fsencode(name)) > 251:
        raise ValueError('Choose a shorter filename.')
    return name + '.png'


def save(image, name):
    filename = png_name(name)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if os.fstat(directory).st_uid != os.getuid():
            raise ValueError('Screenshot directory must be owned by the current user.')
        os.fchmod(directory, 0o700)
        fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, 'wb') as output:
                image.seek(0)
                shutil.copyfileobj(image, output)
                output.flush()
                os.fsync(output.fileno())
        except BaseException:
            os.unlink(filename, dir_fd=directory)
            raise
        return ROOT / filename
    finally:
        os.close(directory)


def rectangle(points):
    (x1, y1), (x2, y2) = points[0], points[-1]
    x, y = math.floor(min(x1, x2)), math.floor(min(y1, y2))
    return x, y, math.ceil(max(x1, x2)) - x, math.ceil(max(y1, y2)) - y


def paint_edit(ctx, tool, points, scale):
    if tool == 'Annotate':
        import cairo
        ctx.set_source_rgb(1, 0.17, 0.22)
        ctx.set_line_width(3 / scale)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.move_to(*points[0])
        for point in points[1:]:
            ctx.line_to(*point)
        ctx.stroke()
    else:
        ctx.rectangle(*rectangle(points))
        if tool == 'Crop':
            ctx.set_source_rgb(0.2, 0.65, 1)
            ctx.set_line_width(2 / scale)
            ctx.stroke()
        else:
            if tool == 'Highlight':
                ctx.set_source_rgba(1, 0.86, 0, 0.45)
            else:
                ctx.set_source_rgb(0, 0, 0)
            ctx.fill()


class Editor:
    """Keep one working raster and replay gestures on undo."""
    def __init__(self, image):
        self.image = image
        self.history = []
        self.reload()

    def reload(self):
        import cairo
        self.image.seek(0)
        self.surface = cairo.ImageSurface.create_from_png(self.image)

    def apply(self, tool, points, scale=1):
        import cairo
        if tool != 'Annotate' and (points[0][0] == points[-1][0] or points[0][1] == points[-1][1]):
            return
        if tool == 'Crop':
            x, y, width, height = rectangle(points)
            cropped = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
            ctx = cairo.Context(cropped)
            ctx.set_source_surface(self.surface, -x, -y)
            ctx.paint()
            self.surface = cropped
        else:
            paint_edit(cairo.Context(self.surface), tool, points, scale)
        self.history.append((tool, points, scale))

    def undo(self):
        previous, self.history = self.history[:-1], []
        self.reload()
        for edit in previous:
            self.apply(*edit)

    def save(self, name):
        if not self.history:
            return save(self.image, name)
        # Keep the original intact for undo after a failed save. Only expose
        # flattened pixels to wl-copy after the exclusive file write succeeds.
        with os.fdopen(os.memfd_create('edited'), 'w+b', buffering=0) as edited:
            self.surface.write_to_png(edited)
            path = save(edited, name)
            os.dup2(edited.fileno(), self.image.fileno(), inheritable=False)
            return path


def editor_controls(editor, box, Gtk, Gdk, save_button):
    tools = Gtk.Box(spacing=6)
    box.add(tools)
    choices = []
    for tool in ('Crop', 'Annotate', 'Highlight', 'Redact'):
        button = Gtk.RadioButton.new_with_label_from_widget(choices[0] if choices else None, tool)
        button.set_mode(False)
        tools.add(button)
        choices.append(button)
    undo = Gtk.Button(label='Undo', sensitive=False)
    tools.pack_end(undo, False, False, 0)
    canvas = Gtk.DrawingArea()
    canvas.set_size_request(680, 390)
    box.add(canvas)
    points = []

    def transform():
        w, h = editor.surface.get_width(), editor.surface.get_height()
        width, height = canvas.get_allocated_width(), canvas.get_allocated_height()
        scale = min(width / w, height / h)
        return (width - w * scale) / 2, (height - h * scale) / 2, scale

    def tool():
        return next(button.get_label() for button in choices if button.get_active())

    def draw(widget, ctx):
        x, y, scale = transform()
        ctx.translate(x, y)
        ctx.scale(scale, scale)
        ctx.set_source_surface(editor.surface)
        ctx.paint()
        if points:
            paint_edit(ctx, tool(), points, scale)

    def pointer(widget, event):
        x, y, scale = transform()
        px, py = (event.x - x) / scale, (event.y - y) / scale
        w, h = editor.surface.get_width(), editor.surface.get_height()
        if event.type == Gdk.EventType.BUTTON_PRESS:
            if event.button == 1 and 0 <= px <= w and 0 <= py <= h:
                save_button.set_sensitive(False)
                tools.set_sensitive(False)
                points[:] = [(px, py)]
        elif points:
            points.append((max(0, min(w, px)), max(0, min(h, py))))
            if event.type == Gdk.EventType.BUTTON_RELEASE and event.button == 1:
                editor.apply(tool(), points.copy(), scale)
                points.clear()
                tools.set_sensitive(True)
                save_button.set_sensitive(True)
                undo.set_sensitive(bool(editor.history))
        widget.queue_draw()

    def revert(button):
        editor.undo()
        button.set_sensitive(bool(editor.history))
        canvas.queue_draw()

    undo.connect('clicked', revert)
    canvas.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                      Gdk.EventMask.BUTTON1_MOTION_MASK)
    canvas.connect('draw', draw)
    for signal in ('button-press-event', 'motion-notify-event', 'button-release-event'):
        canvas.connect(signal, pointer)


def preview(image, name):
    try:
        import cairo
        import gi
        gi.require_version('Gtk', '3.0')
        gi.require_version('Gdk', '3.0')
        gi.require_foreign('cairo')
        from gi.repository import Gdk, GLib, Gtk
    except ImportError as error:
        raise ValueError('Screenshot preview requires python-gobject, python-cairo and gtk3.') from error
    if not Gtk.init_check()[0]:
        raise ValueError('Cannot open the screenshot preview.')
    GLib.set_prgname('minimal-screenshot')
    try:
        editor = Editor(image)
    except cairo.Error as error:
        raise ValueError('Cannot preview the captured image.') from error

    dialog = Gtk.Dialog(title='Screenshot', modal=True, resizable=False)
    dialog.add_buttons('Cancel', Gtk.ResponseType.CANCEL, 'Save', Gtk.ResponseType.ACCEPT)
    dialog.set_default_response(Gtk.ResponseType.ACCEPT)
    dialog.get_widget_for_response(Gtk.ResponseType.ACCEPT).get_style_context().add_class('suggested-action')
    box = dialog.get_content_area()
    box.set_border_width(14)
    box.set_spacing(12)
    editor_controls(editor, box, Gtk, Gdk, dialog.get_widget_for_response(Gtk.ResponseType.ACCEPT))
    row = Gtk.Box(spacing=8)
    row.add(Gtk.Label(label='~/Pictures/Screenshots/'))
    entry = Gtk.Entry(text=name, activates_default=True, hexpand=True, width_chars=32)
    entry.get_accessible().set_name('Screenshot filename')
    row.add(entry)
    box.add(row)
    warning = Gtk.Label(xalign=0)
    warning.get_style_context().add_class('error')
    warning.set_no_show_all(True)
    box.add(warning)
    dialog.show_all()
    entry.grab_focus()
    entry.select_region(0, len(name) - 4)
    try:
        while dialog.run() == Gtk.ResponseType.ACCEPT:
            try:
                return editor.save(entry.get_text())
            except FileExistsError:
                warning.set_text('That filename exists. Choose another name.')
            except (ValueError, cairo.Error) as error:
                warning.set_text(str(error))
            except OSError as error:
                warning.set_text('Could not save the screenshot. ' + (error.strerror or 'Check folder permissions.'))
            warning.show()
            entry.grab_focus()
        raise Cancelled()
    finally:
        dialog.destroy()
        dialog.get_display().flush()


NOTIFY = ['notify-send', '--app-name=Screenshot', '--expire-time=4500']


def start_notification(path):
    try:
        return subprocess.Popen(NOTIFY + ['--action', 'open=Open', '--', 'Screenshot saved',
                                          f'~/Pictures/Screenshots/{path.name}'],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def handle_open(process, path):
    try:
        reply, _ = process.communicate(timeout=8)
        if reply.strip() == 'open' and path.is_file() and not path.is_symlink():
            subprocess.Popen(['xdg-open', str(path)], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    except (OSError, subprocess.SubprocessError):
        pass


def capture(mode, notify=False):
    args = capture_args(mode)
    with os.fdopen(os.memfd_create('screenshot'), 'w+b', buffering=0) as image:
        command(['grim', '-t', 'png', '-l', '1', *args, '-'], stdout=image, timeout=30)
        image.seek(0)
        if image.read(len(PNG_SIGNATURE)) != PNG_SIGNATURE:
            raise ValueError('Capture did not produce a PNG image.')
        name = f'Screenshot-{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(6)}.png'
        path = preview(image, name)
        process = start_notification(path) if notify else None
        result = {'status': 'saved', 'path': str(path), 'copied': True}
        image.seek(0)
        try:
            # wl-copy forks a clipboard owner. No captured pipes should outlive its parent.
            subprocess.run(['wl-copy', '--type', 'image/png'], stdin=image, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError) as error:
            result.update(copied=False, error=f'Screenshot saved, but clipboard copy failed: {error}')
    return result, process


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('region', 'window', 'display', 'focused-display'))
    parser.add_argument('--notify', action='store_true', help='Show a desktop notification with an Open action')
    args = parser.parse_args(argv)
    process = None
    try:
        result, process = capture(args.mode, args.notify)
    except (Cancelled, KeyboardInterrupt):
        result = {'status': 'cancelled', 'copied': False}
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result = {'status': 'error', 'copied': False, 'error': str(error)}
    print(json.dumps(result), flush=True)
    if args.notify and 'error' in result:
        message = (['Screenshot saved, clipboard copy failed', 'The PNG is in ~/Pictures/Screenshots.']
                   if result['status'] == 'saved' else ['Screenshot failed', 'Check capture permissions.'])
        try:
            command(NOTIFY + ['--', *message], timeout=3)
        except (OSError, subprocess.SubprocessError):
            pass
    if process is not None:
        handle_open(process, Path(result['path']))
    return 1 if 'error' in result else 0


if __name__ == '__main__':
    sys.exit(main())
