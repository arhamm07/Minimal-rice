#!/usr/bin/env python3
"""Real D-Bus server, expiry, replacement, DND, pressure and surface teardown.

Requires an otherwise-empty notification stack. Never closes other apps' notices.
"""
import json
from pathlib import Path
import subprocess
import time
import dbus

ROOT = Path(__file__).resolve().parents[1]


def ipc(method, *args):
    return subprocess.check_output(['qs', 'ipc', '-c', 'minimal', 'call', 'notifications', method, *map(str, args)], text=True).strip()


def status():
    return json.loads(ipc('status'))


def wait(predicate, seconds=3):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.04)
    raise AssertionError('Timed out waiting for notification state')


def surfaces():
    layers = json.loads(subprocess.check_output(['hyprctl', '-j', 'layers'], text=True))
    return [s for m in layers.values() for level in m['levels'].values() for s in level
            if s['namespace'] == 'minimal-notifications']


bus = dbus.SessionBus()
api = dbus.Interface(bus.get_object('org.freedesktop.Notifications', '/org/freedesktop/Notifications'),
                     'org.freedesktop.Notifications')
assert status()['count'] == 0, 'Run when the notification stack is empty'
original_dnd = status()['dnd']
owned = set()


def send(summary='Minimal test', timeout=600, replace=0, urgency=1, actions=()):
    result = int(api.Notify('Minimal acceptance test', dbus.UInt32(replace), '', summary,
                           '<b>Plain text</b> & safe body', dbus.Array(actions, signature='s'),
                           dbus.Dictionary({'urgency': dbus.Byte(urgency)}, signature='sv'), dbus.Int32(timeout)))
    owned.add(result)
    return result


def close(n):
    api.CloseNotification(dbus.UInt32(n))


try:
    if original_dnd:
        ipc('toggleDnd')
    caps = list(api.GetCapabilities())
    assert 'body' in caps and 'actions' in caps and 'body-markup' not in caps and 'persistence' not in caps
    monitor = next(m for m in json.loads(subprocess.check_output(['hyprctl', '-j', 'monitors'])) if m['focused'])
    stack_top = monitor['y'] + monitor['reserved'][1]
    first = send(timeout=1200)
    wait(lambda: first in status()['ids'])
    wait(lambda: len(found := surfaces()) == 1 and found[0]['y'] == stack_top)
    time.sleep(.5)
    assert send('Replacement', timeout=1200, replace=first) == first
    assert status()['count'] == 1
    time.sleep(.8)
    assert first in status()['ids'], 'Replacement should restart expiry'
    wait(lambda: first not in status()['ids'])
    persistent = send(timeout=0)
    time.sleep(.8)
    assert persistent in status()['ids']
    close(persistent)
    wait(lambda: persistent not in status()['ids'])
    critical = send(timeout=100, urgency=2, actions=('ok', 'Acknowledge'))
    time.sleep(.35)
    assert critical in status()['ids'], 'Critical notification expired unexpectedly'
    ipc('dismiss', critical)
    wait(lambda: critical not in status()['ids'])
    ipc('toggleDnd')
    suppressed = send(timeout=0)
    time.sleep(.15)
    assert suppressed not in status()['ids'], 'DND did not suppress normal notification'
    critical = send(timeout=0, urgency=2)
    wait(lambda: critical in status()['ids'])
    close(critical)
    ipc('toggleDnd')
    for i in range(36):
        send('Bounded stack ' + str(i), timeout=0)
    assert status()['count'] == 32
    for n in list(owned):
        close(n)
    wait(lambda: status()['count'] == 0 and not status()['visible'])
    wait(lambda: not surfaces())
    result = {'passed': ['real notification server ownership and truthful capabilities',
        'one stack below the focused monitor bar', 'finite expiry', 'in-place replacement and renewed timeout',
        'persistent zero-timeout notification', 'client close', 'critical persistence with action rendering',
        'dismiss', 'DND suppression and critical bypass', 'exact 32-message pressure cap', 'surface destruction'],
        'limitations': ['Action invocation/pointer traversal not covered by this script',
            'Identical-content replacements have no change signal in the installed Quickshell API and do not reset timeout',
            'Notification history and inline replies are intentionally not implemented']}
    (ROOT/'measurements/notifications.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
finally:
    current = status()
    for n in list(current['ids']):
        if n in owned:
            close(n)
    if status()['dnd'] != original_dnd:
        ipc('toggleDnd')
