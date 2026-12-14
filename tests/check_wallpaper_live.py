#!/usr/bin/env python3
"""Real picker validation. Reapplies only the already selected wallpaper."""
import json
import os
from pathlib import Path
import re
import subprocess
import time

PROJECT = Path(__file__).resolve().parents[1]
QS = str(Path.home()/'.local/bin/qs')
STATE = Path.home()/'.local/state/minimal-shell/wallpaper.json'

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def ipc(method, *args):
    return run(QS, 'ipc', '-c', 'minimal', 'call', 'bar', method, *map(str,args))

def status():
    return json.loads(ipc('popupStatus'))

def wait_for(predicate, timeout=8):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate(): return
        time.sleep(.1)
    raise AssertionError('Picker timeout: '+str(status()))

def close():
    ipc('closePopup')
    wait_for(lambda:not status()['loaded'])

def open_picker():
    close()
    assert ipc('openPopup','wallpaper')=='true'
    wait_for(lambda: status()['contentLoaded'] and status()['details'].get('count',0)>0 and not status()['details'].get('busy',True))

inventory=json.loads(run('python3',str(PROJECT/'scripts/wallpaper.py'),'list'))
original=json.loads(STATE.read_text())
assert original['path'] in [image['path'] for image in inventory['images']]
open_picker()
assert status()['details']['count']==len(inventory['images'])
ipc('searchWallpapers','no-match-8ec01b-deadbeef')
assert status()['details']['filteredCount']==0
assert ipc('selectWallpaper',0)=='false'
ipc('searchWallpapers','')
assert status()['details']['filteredCount']==len(inventory['images'])
index=next(i for i,image in enumerate(inventory['images']) if image['path']==original['path'])
assert ipc('selectWallpaper',index)=='true'
wait_for(lambda:status()['details']['previewStatus']==1)
# Actual helper and static backend path. Preserve the user's existing choice and mode.
assert json.loads(STATE.read_text())==original, 'User changed selection, refusing to overwrite it'
assert ipc('applyWallpaper')=='true'
wait_for(lambda: not status()['details']['busy'] and status()['details']['message']=='Applied. Saved for login.')
assert json.loads(STATE.read_text())==original
assert run('systemctl','--user','is-active','minimal-wallpaper.service')=='active'
assert run('systemctl','--user','is-enabled','minimal-wallpaper.service')=='enabled'

for mode in ['controls','wifi','bluetooth','calendar','power','wallpaper']:
    close()
    ipc('openPopup',mode)
    wait_for(lambda:status()['contentLoaded'])
    assert run('hyprctl','dispatch','hl.dsp.send_shortcut({mods="", key="Escape"})')=='ok'
    wait_for(lambda:not status()['loaded'])

for _ in range(10):
    open_picker()
    close()

shell_pid=int(run('systemctl','--user','show','minimal-shell.service','-p','MainPID','--value'))
wall_pid=int(run('systemctl','--user','show','minimal-wallpaper.service','-p','MainPID','--value'))
assert Path(f'/proc/{shell_pid}/exe').resolve()==Path.home()/'.local/opt/quickshell-0.3.2-qt6.12.1/bin/quickshell'
assert Path(f'/proc/{wall_pid}/comm').read_text().strip()=='swaybg'
assert 'built against Qt' not in run(QS,'log','-c','minimal','--no-color')
assert not run('hyprctl','configerrors')

def ticks(pid):
    fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
    return int(fields[11])+int(fields[12])

def memory(pid):
    result={}
    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
        if ':' in line:
            key,value=line.split(':',1)
            if value.strip().endswith('kB'):result[key]=int(value.split()[0])
    return result

before={pid:ticks(pid) for pid in [shell_pid,wall_pid]}
start=time.monotonic()
time.sleep(65)
elapsed=time.monotonic()-start
result={'sample_seconds':round(elapsed,3),'screens':json.loads(ipc('status'))['screens'],
        'shell':{'cpu_percent_one_core':round((ticks(shell_pid)-before[shell_pid])/os.sysconf('SC_CLK_TCK')/elapsed*100,4),'memory_kib':memory(shell_pid)},
        'wallpaper':{'cpu_percent_one_core':round((ticks(wall_pid)-before[wall_pid])/os.sysconf('SC_CLK_TCK')/elapsed*100,4),'memory_kib':memory(wall_pid)},
        'wallpaper_count':len(inventory['images']),'popup_state':status(),
        'passed':['Qt-matching local runtime active, no mismatch warning','search filtering and invalid selection handling','single preview ready','reapply existing choice through QML/helper/systemd/swaybg','saved path and fit mode preserved','wallpaper service enabled and active, no resident Python','real Escape dismissal for all six popups','ten additional wallpaper open/close cycles','no Hyprland config errors'],
        'limits':'Short live sample after caches warm, not controlled idle or leak proof. PSS apportions shared pages and excludes some GPU memory. Login startup not exercised.'}
(PROJECT/'measurements/polished.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
