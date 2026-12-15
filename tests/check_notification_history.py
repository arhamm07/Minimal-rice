#!/usr/bin/env python3
"""Real notification history test. Requires empty history and toasts, preserves DND.
Uses only synthetic text and removes owned history IDs on exit.
"""
import json
from pathlib import Path
import subprocess
import time
import dbus

ROOT = Path(__file__).resolve().parents[1]

def ipc(method, *args):
    return subprocess.check_output(['qs', 'ipc', '-c', 'minimal', 'call', 'notifications', method,
                                    *map(str, args)], text=True).strip()

def status():
    return json.loads(ipc('status'))

def wait(test):
    until = time.monotonic() + 4
    while time.monotonic() < until:
        if test():
            return
        time.sleep(.05)
    raise AssertionError('Notification history state timed out')

def surfaces():
    layers = json.loads(subprocess.check_output(['hyprctl', '-j', 'layers']))
    return [x for m in layers.values() for level in m['levels'].values() for x in level
            if x['namespace'] == 'minimal-notification-history']

initial = status()
assert initial['count'] == initial['historyCount'] == 0 and not initial['historyVisible']
api = dbus.Interface(dbus.SessionBus().get_object('org.freedesktop.Notifications', '/org/freedesktop/Notifications'),
                     'org.freedesktop.Notifications')
owned = []

def send(summary='History acceptance', replace=0, transient=False, timeout=180):
    result = int(api.Notify('Minimal history test', dbus.UInt32(replace), '', summary, 'Synthetic test only',
        dbus.Array([], signature='s'), dbus.Dictionary({'transient': dbus.Boolean(transient)}, signature='sv'),
        dbus.Int32(timeout)))
    owned.append(result)
    return result

try:
    if initial['dnd']:
        ipc('toggleDnd')
    n = send(timeout=1200)
    wait(lambda: status()['historyCount'] == 1)
    assert send('Replaced text', replace=n, timeout=200) == n
    wait(lambda: status()['count'] == 0)
    assert status()['historyCount'] == 1, 'History must survive popup expiration'
    send(transient=True)
    wait(lambda: status()['count'] == 0)
    assert status()['historyCount'] == 1, 'Transient notices must not be retained'
    ipc('toggleDnd')
    send('DND retained without toast')
    wait(lambda: status()['historyCount'] == 2)
    assert status()['count'] == 0
    ipc('toggleHistory')
    wait(lambda: len(surfaces()) == 1)
    subprocess.run(['hyprctl', 'dispatch', 'hl.dsp.send_shortcut({mods="", key="Escape"})'], check=True, stdout=subprocess.DEVNULL)
    wait(lambda: not surfaces())
    for i in range(105):
        send('Bounded history ' + str(i))
    assert status()['historyCount'] == 100 and status()['count'] == 0
    # All history is from this test because the starting state was empty and DND is active.
    # Remove by owned IDs rather than clearing any concurrently arriving personal notice.
    for n in set(owned):
        ipc('removeHistory', n)
    assert status()['historyCount'] == 0
    ipc('clearHistory')
    result = {'passed': ['replacement keeps one history entry', 'history survives expiry',
        'transient exclusion', 'DND captures history without toast', 'lazy history surface creation/destruction',
        '100 entry cap', 'real Escape dismissal', 'owned ID removal and empty-history clear'],
        'limitations': ['No user notification content read or persisted', 'Pointer traversal not covered']}
    (ROOT/'measurements/notification-history.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
finally:
    ipc('closeHistory')
    for n in set(owned):
        api.CloseNotification(dbus.UInt32(n))
        ipc('removeHistory', n)
    if status()['dnd'] != initial['dnd']:
        ipc('toggleDnd')
