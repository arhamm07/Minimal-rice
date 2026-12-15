#!/usr/bin/env python3
"""Exercise native scrolling using only owned windows on an empty workspace.

Briefly switches workspace focus. Restores active workspaces/focus afterward.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
CLASS = 'minimal-scrolling-acceptance'


def read(kind):
    return json.loads(subprocess.check_output(['hyprctl', '-j', kind], text=True))


def dispatch(expr):
    result = subprocess.check_output(['hyprctl', 'dispatch', expr], text=True).strip()
    assert result == 'ok', result


def wait(predicate, seconds=6):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if predicate():
            return
        time.sleep(.07)
    raise AssertionError('Timed out waiting for scrolling layout')


def clients():
    return [c for c in read('clients') if c['class'] == CLASS]


assert 'scrolling' in subprocess.check_output(['hyprctl', 'getoption', 'general:layout'], text=True)
before = read('monitors')
active = read('activewindow')
assert not any(c['workspace']['id'] == 5 for c in read('clients')), 'Workspace 5 must be empty'
assert not clients(), 'An earlier acceptance window is still open'
procs = []
try:
    dispatch('hl.dsp.focus({ workspace = 5 })')
    for i in range(3):
        p = subprocess.Popen(['kitty', '--class', CLASS, '--title', 'Scrolling test ' + str(i + 1),
                              '/usr/bin/sleep', '90'], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(p)
        wait(lambda: len(clients()) == i + 1)
    time.sleep(.3)
    initial = clients()
    assert all(c['workspace']['id'] == 5 and not c['floating'] for c in initial)
    assert len({c['at'][0] for c in initial}) == 3, 'Windows did not form three columns'
    widths = [c['size'][0] for c in initial]
    assert max(widths) - min(widths) <= 4, widths
    assert all(800 < width < 1100 for width in widths), widths
    # Last-created window is focused. Moving left must pan the native tape.
    focused = read('activewindow')['address']
    positions = {c['address']: c['at'][0] for c in initial}
    dispatch('hl.dsp.layout("focus l")')
    wait(lambda: read('activewindow')['address'] != focused)
    dispatch('hl.dsp.layout("focus l")')
    wait(lambda: any(c['at'][0] != positions[c['address']] for c in clients()))
    dispatch('hl.dsp.layout("colresize +conf")')
    time.sleep(.2)
    assert read('activewindow')['size'][0] > min(widths) + 100
    dispatch('hl.dsp.layout("focus r")')
    dispatch('hl.dsp.layout("consume")')
    time.sleep(.2)
    grouped = clients()
    assert len({c['at'][0] for c in grouped}) == 2
    dispatch('hl.dsp.layout("expel")')
    time.sleep(.2)
    assert len({c['at'][0] for c in clients()}) == 3
    dispatch('hl.dsp.layout("swapcol r")')
    dispatch('hl.dsp.layout("center")')
    dispatch('hl.dsp.window.fullscreen({ mode = "fullscreen", action = "set" })')
    time.sleep(.2)
    assert read('activewindow')['fullscreen'] != 0
    dispatch('hl.dsp.window.fullscreen({ mode = "fullscreen", action = "unset" })')
    assert not subprocess.check_output(['hyprctl', 'configerrors'], text=True).strip()
    result = {'passed': ['native scrolling active', 'three real Kitty windows as equal-width columns',
        'focus navigation pans tape', 'configured-width cycling', 'consume into column',
        'expel to separate column', 'swap and center dispatches', 'layout-aware fullscreen toggle',
        'clean compositor config'], 'initial_columns': [{'at': c['at'], 'size': c['size']} for c in initial],
        'limitations': ['Keyboard binding presence checked separately, dispatches exercised directly',
            'Touchpad scrolling gestures not added or tested']}
    (ROOT/'measurements/scrolling.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
finally:
    for p in procs:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)
            p.wait(timeout=5)
    for monitor in before:
        workspace = monitor['activeWorkspace']['id']
        if workspace > 0:
            dispatch(f'hl.dsp.focus({{ workspace = {workspace} }})')
    if active.get('address'):
        dispatch('hl.dsp.focus({ window = "address:' + active['address'] + '" })')
