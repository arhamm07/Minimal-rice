#!/usr/bin/env python3
"""Safe appearance and native Wi-Fi acceptance. Never changes connection state or locks."""
import configparser
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HOME=Path.home()
PROJECT=HOME/'.config/quickshell/minimal'

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import palette as theme
colors = theme.current(HOME)


def run(*args):return subprocess.check_output(args,text=True).strip()
def ipc(method,*args):return run('qs','ipc','-c','minimal','call','bar',method,*args)
def status():return json.loads(ipc('popupStatus'))
def wait_for(predicate):
    end=time.monotonic()+5
    while time.monotonic()<end:
        if predicate():return
        time.sleep(.1)
    raise AssertionError('Expected popup/service state not reached')

before=run('nmcli','-t','-f','DEVICE,TYPE,STATE','device','status')
ipc('closePopup');ipc('openPopup','wifi')
wait_for(lambda:status()['contentLoaded'])
initial=status()['details']
assert initial['available'] and initial['enabled'] and not initial['scanning']
assert any(n['connected'] for n in initial['networks'])
assert ipc('scanWifi')=='true'
wait_for(lambda:json.loads(ipc('status'))['wifiScanning']==[True])
ipc('closePopup')
wait_for(lambda:json.loads(ipc('status'))['wifiScanning']==[False])
assert before==run('nmcli','-t','-f','DEVICE,TYPE,STATE','device','status')
for mode in ['controls','wifi','bluetooth','calendar','power','wallpaper']:
    ipc('closePopup');ipc('openPopup',mode)
    wait_for(lambda:status()['contentLoaded'])
    if mode=='power':
        for action in ['Logout','Reboot','Shutdown']:
            assert ipc('requestPower',action)=='true'
            assert status()['details']['pendingAction']==action
            ipc('cancelPower')
    assert run('hyprctl','dispatch','hl.dsp.send_shortcut({mods="", key="Escape"})')=='ok'
    wait_for(lambda:not status()['loaded'])
assert run('gsettings','get','org.gnome.desktop.interface','color-scheme')=="'prefer-dark'"
assert run('gsettings','get','org.gnome.desktop.interface','cursor-theme')=="'Bibata-Modern-Ice'"
for version in ['gtk-3.0','gtk-4.0']:
    config=configparser.ConfigParser();config.read(HOME/'.config'/version/'settings.ini')
    assert config['Settings']['gtk-application-prefer-dark-theme']=='1'
    assert config['Settings']['gtk-theme-name']==('Minimal-Slate-A' if theme.live_gtk(HOME) else 'Breeze-Dark')
fetch=run('fastfetch','--config',str(PROJECT/'integration/fastfetch.jsonc'))
assert 'Arch Linux' in fetch and 'memory' in fetch
lock=HOME/'.config/hypr/hyprlock.conf'
assert lock.read_bytes() == theme.render('hypr/hyprlock.conf', colors)
# Source-validated installed binary parses config first, then fails against a deliberately nonexistent display.
locklog=(HOME/'.cache/minimal-hyprlock-validation.log').read_text()
assert "Couldn't connect to a wayland compositor" in locklog
assert not re.search(r'config.*(error|failed)|invalid.*(config|value)',locklog,re.I)
assert not run('hyprctl','configerrors')
log=run('qs','log','-c','minimal','--no-color')
assert 'ERROR' not in log and 'ReferenceError' not in log
result={'passed':['native Wi-Fi real network inventory','explicit scan and close cleanup','current Wi-Fi connection untouched','all six popup types load and dismiss with real Escape','safe power request/cancel states','GTK3/4 and desktop dark preference','Bibata Modern Ice preference','Fastfetch default config renders','installed Hyprlock parser accepted themed config before nonexistent-display abort','Hyprland error-free'],
        'limitations':['No real Wi-Fi connect/password or disconnect to preserve active connection','Hyprlock not actually locked/unlocked','SDDM test-mode rendering does not prove real login authentication','Some apps need restart or their own dark setting'],
        'sddm_installed':Path('/etc/sddm.conf.d/90-minimal-slate.conf').exists()}
(PROJECT/'measurements/unified-theme.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
