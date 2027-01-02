#!/usr/bin/env python3
"""Reapply the minimal dark appearance to this user's desktop. No root needed.
Existing files are backed up first. Apps with their own themes may need restart.
"""
import configparser
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import palette as theme_colors

HOME=Path.home()
PROJECT=HOME/'.config/quickshell/minimal'
backup=HOME/('minimal-appearance-backup-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
backup.mkdir(mode=0o700)

def preserve(path):
    if path.exists() or path.is_symlink():
        destination=backup/path.relative_to(HOME)
        destination.parent.mkdir(parents=True,exist_ok=True)
        if path.is_dir():shutil.copytree(path,destination,symlinks=True)
        else:shutil.copy2(path,destination,follow_symlinks=False)

def ini(path,section,values):
    preserve(path)
    parser=configparser.ConfigParser(interpolation=None,strict=False)
    parser.optionxform=str
    parser.read(path)
    if not parser.has_section(section):parser.add_section(section)
    parser[section].update(values)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w') as stream:parser.write(stream,space_around_delimiters=False)

(backup/'gnome-interface.dconf').write_text(subprocess.check_output(['dconf','dump','/org/gnome/desktop/interface/'],text=True))
live=(HOME/'.local/share/themes/Minimal-Slate-A/gtk-3.0/gtk.css').is_file()
theme='Minimal-Slate-A' if live else 'Breeze-Dark'
for version in ['gtk-3.0','gtk-4.0']:
    ini(HOME/'.config'/version/'settings.ini','Settings',{
        'gtk-theme-name':theme,'gtk-application-prefer-dark-theme':'1','gtk-icon-theme-name':'Papirus-Dark',
        'gtk-font-name':'JetBrainsMono Nerd Font 10','gtk-cursor-theme-name':'Bibata-Modern-Ice','gtk-cursor-theme-size':'24'})
# Replace the user link itself when GTK 4 points to a packaged stylesheet.
snapshot=Path(__file__).resolve().parents[1]/'config'
def install_palette(relative):
    target=HOME/'.config'/relative
    preserve(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.is_symlink():target.unlink()
    shutil.copyfile(snapshot/relative,target)
    return str(target)

if not live:install_palette('gtk-4.0/gtk.css')
install_palette('fontconfig/conf.d/55-minimal-slate.conf')
for version in ['qt5ct','qt6ct']:
    palette=install_palette(version+'/colors/minimal-slate.conf')
    fonts=configparser.ConfigParser(interpolation=None)
    fonts.read(snapshot/version/(version+'.conf'))
    ini(HOME/'.config'/version/(version+'.conf'),'Appearance',{
        'style':'Fusion','custom_palette':'true','color_scheme_path':palette,'icon_theme':'Papirus-Dark'})
    ini(HOME/'.config'/version/(version+'.conf'),'Fonts',dict(fonts['Fonts']))
for relative in ['.local/share/icons/default/index.theme','.icons/default/index.theme']:
    path=HOME/relative;preserve(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('[Icon Theme]\nInherits=Bibata-Modern-Ice\n')
colors = theme_colors.current(HOME)
lock = HOME / theme_colors.LOCK
preserve(lock)
theme_colors.cache_lock(HOME, colors)
theme_colors.write(lock, theme_colors.render('hypr/hyprlock.conf', colors))
target = HOME/'.config/fastfetch/config.jsonc'
preserve(target)
target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(PROJECT/'integration/fastfetch.jsonc', target)
settings={'XCURSOR_THEME':'Bibata-Modern-Ice','XCURSOR_SIZE':'24','QT_QPA_PLATFORMTHEME':'gtk3'}
for relative,prefix in [('.config/environment.d/60-minimal-appearance.conf',''),('.config/uwsm/env','export ')]:
    path=HOME/relative;preserve(path);path.parent.mkdir(parents=True,exist_ok=True)
    # Keep existing uwsm exports outside our managed block.
    existing=path.read_text() if path.exists() else ''
    start='# BEGIN MINIMAL APPEARANCE\n';end='# END MINIMAL APPEARANCE\n'
    if start in existing and end in existing:
        first,rest=existing.split(start,1);existing=first+rest.split(end,1)[1]
    block=start+''.join(prefix+key+'='+value+'\n' for key,value in settings.items())+end
    path.write_text(existing.rstrip()+'\n'+block)
for key,value in [('font-name','JetBrainsMono Nerd Font 10'),('monospace-font-name','JetBrainsMono Nerd Font 11'),('document-font-name','JetBrainsMono Nerd Font 11'),('color-scheme','prefer-dark'),('gtk-theme',theme),('icon-theme','Papirus-Dark'),('cursor-theme','Bibata-Modern-Ice'),('cursor-size','24')]:
    subprocess.run(['gsettings','set','org.gnome.desktop.interface',key,value],check=True)
subprocess.run(['systemctl','--user','set-environment',*[key+'='+value for key,value in settings.items()]],check=True)
subprocess.run(['hyprctl','setcursor','Bibata-Modern-Ice','24'],check=True)
print('Applied. Backup:',backup)
print('Persistent compositor environment is also recorded in integration/appearance-env.lua.')
