# Minimal slate/sage desktop integration

## Ridgeline

The lock and login screens keep the same mountain outline when you change wallpapers. The picker takes the accent from your wallpaper. Choose Sage for a fixed green tint, or use Undo to restore the previous colors.

Hyprlock reads a local copy of the tinted artwork from `~/.local/state/minimal-shell/ridgeline.png`. SDDM uses its own copy of the black mask and the accent in `theme.conf.user`. The greeter doesn't need access to your home directory. Both screens use black behind the clock if the artwork is unavailable.

The portable installer leaves SDDM alone. The login theme on this machine uses a root-owned mask and QML file. Only the existing color setting needs to change when you switch wallpapers.

## Active files
- `WifiView.qml`: on-demand NetworkManager list and bounded explicit scan. Normal connections stay native. Advanced enterprise/security configuration uses existing `nm-connection-editor`.
- `PopupPanel.qml` and `PowerMenu.qml`: Compact keyboard menu with arrow navigation. Lock acts immediately. Log out, restart and shut down require confirmation with Cancel focused. Actual power execution is not exposed through IPC.
- GTK: `~/.config/gtk-{3,4}.0/settings.ini`, Breeze-Dark with Minimal Slate color overrides, Papirus-Dark and a dark preference. GTK 3 includes the Thunar rules. GTK 4 imports the installed Breeze-Dark CSS and overrides its named colors locally.
- Qt: The active `QT_QPA_PLATFORMTHEME=gtk3` bridge uses GTK settings. Qt5ct and Qt6ct have matching Fusion palettes in their respective `colors/minimal-slate.conf` files for apps using those plugins.
- Cursor: Bibata-Modern-Ice 24, desktop preferences plus `~/.icons/default/index.theme`, `~/.local/share/icons/default/index.theme`, environment.d/UWSM and Hyprland environment.
- `hyprlock.conf` is copied to `~/.config/hypr/hyprlock.conf` and explicitly selected by the shell lock action.
- `fastfetch.jsonc` is copied to `~/.config/fastfetch/config.jsonc`.
- SDDM: root-owned theme `/usr/share/sddm/themes/minimal-slate`, override `/etc/sddm.conf.d/90-minimal-slate.conf`. Theme source is `sddm-minimal-slate/`.

Some applications need restarting to inherit environment/theme settings. Independent in-app light/dark preferences can override desktop settings. Native themes are requests, not a guarantee that every application supports them.

## Reapplication
Run as the normal desktop user:
```sh
python3 ~/.config/quickshell/minimal/integration/apply-appearance.py
```
This preserves existing files before updating narrow settings. It does not install packages or restart applications. The compositor's currently applied variables are recorded in `appearance-env.lua`; keep only one assignment per variable if incorporating this snippet into a different config.

SDDM installation needs actual administrator authentication in a normal terminal:
```sh
pkexec /usr/bin/python3 ~/.config/quickshell/minimal/integration/install-sddm.py
```
The installer uses the reviewed local source at this machine's `/home/arhamm/.config/quickshell/minimal/integration`. The graphical polkit agent did not authenticate the agent-tool caller; a visible user-controlled terminal successfully authenticated installation. The installer only copies theme files and the theme/cursor selection override. It does not restart SDDM, log out the session, or alter PAM, accounts, autologin or session definitions.

For the first setup of dynamic SDDM colors on this machine, run the following once after installing the theme. This backs up the theme and lets your desktop update the accent without changing the greeter code.

```sh
cd ~/.config/quickshell/minimal
accent=$(python3 -c 'from pathlib import Path; from scripts import palette; p = palette.current(Path.home()); print("sage" if p == palette.SAGE else p["accent"])')
pkexec /usr/bin/python3 integration/login-colors.py "$accent"
```

Preview without changing login state:
```sh
sddm-greeter-qt6 --test-mode --theme ~/.config/quickshell/minimal/integration/sddm-minimal-slate
```
Close its preview windows when finished. Test mode is not a real authentication test.

## Evidence and limitations
- The real Qt6 SDDM greeter rendered the complete theme successfully on both displays with no QML errors; installed source compared byte-for-byte with the previewed source and root ownership/permissions were checked.
- Integrated safe tests exercised all six popup types through actual load/unload and Escape delivery, bounded Wi-Fi scanning and cleanup, power request/cancel, appearance preferences, Fastfetch rendering and clean Hyprland/runtime logs.
- Qt6 qmllint exits successfully; dynamic plugin-metadata warnings remain as documented in the main README.
- The installed Hyprlock v0.9.8 parser accepted the theme before an intentional nonexistent-display abort. No real lock/unlock was performed.
- No actual logout, reboot, shutdown, login authentication, Wi-Fi password connection or disconnect was performed, to protect the active session and network. New Bluetooth pairing remains a manual acceptance item.
- No continuous scanning, blur, shadows or extra resident theme processes were introduced. The later launcher/compositor integration below adds only short, event-driven transitions.

## Launcher, file manager and compositor
Fuzzel remains the launcher on **Super+Space**. It now uses the shell's opaque slate background, sage search matches, selected-row tint, Papirus-Dark application icons and a compact eight-row rounded layout. No custom launcher or extra daemon is needed. Thunar, opened by **Super+E**, uses matching slate backgrounds, sage selections and borders, Papirus-Dark icons and JetBrainsMono Nerd Font through a Thunar-scoped GTK3 style (`~/.config/gtk-3.0/gtk.css`) plus `~/.config/xfce4/xfconf/xfce-perchannel-xml/thunar.xml` preferences (details view, folders first, 100% zoom). The CSS is scoped to `.thunar` so other GTK3 applications keep Breeze-Dark. Already-open Thunar windows need reopening or restarting the Thunar daemon (`thunar -q`).

`hyprland-theme.lua` is installed as `~/.config/hypr/minimal-theme.lua` and loaded in place of the stock appearance block. It sets sage active borders, slate inactive borders, 8px outer/4px inner gaps and 10px rounding. Blur and shadows are explicitly disabled. Windows open from 98% size in 150ms and close in 100ms, moves/resizes ease in 120ms, and workspaces slide 14% horizontally while fading over 180ms. Quickshell popups, notification panels and level indicators scale from 91% over 170ms and exit in 100ms. Other layers fade. The bar moves its active workspace highlight over 160ms, even on empty workspaces. All motion stops between changes. Actual rendering time depends on the system.

Reapply with `python3 integration/apply-app-themes.py`, then `hyprctl reload config-only`. The installer backs up affected existing files to `~/minimal-app-theme-backup-<local timestamp>/`, records absent files in `manifest.json`, preserves monitor mappings/keybindings/environment outside the stock appearance block, and aborts if it cannot identify that block safely. Theme files are replaced intentionally, so review future personal theme edits before reapplying. Reapplication avoids duplicate includes. No packages or new services are installed.

Validation: `python3 -m unittest discover -s tests -p 'test_*.py'` and `python3 tests/check_app_themes.py`. The actual Fuzzel launcher was mapped and visually inspected, then only that owned preview was closed without launching an app. The Thunar CSS and xfconf files are installed from the same integration sources. Effective compositor options/animation inheritance and clean config errors were checked. All six shell popup types and 60 further open/close cycles passed with motion enabled. See `measurements/app-themes.json`. No new idle-performance benchmark or exhaustive previewer interaction is claimed.

To roll back this addition, compare the backed-up `hyprland.lua` appearance block with the current file and restore only that block if other settings have since changed. Restore any prior Fuzzel/Thunar/theme files marked present in the backup manifest, and remove the newly introduced theme files marked absent only when intentionally reverting them. Once the stock appearance block is restored, the standalone `minimal-theme.lua` is unused. Run `hyprctl reload config-only`, not a session restart.

## Backup and rollback
The original user appearance was backed up to `~/minimal-theme-backup-20261214-1635/` before changes. It includes the previously existing GTK, Qt, Hyprland and cursor default files, plus the GNOME interface dconf dump. Newly created Fastfetch, environment/UWSM and lock files had no previous copy to restore. Each later run of `apply-appearance.py` makes a separate `~/minimal-appearance-backup-<timestamp>/` tree. Restore individual corresponding files, or compare before restoring the whole compositor config so unrelated later edits are not overwritten. Restore GNOME interface settings from the saved dump with `dconf load /org/gnome/desktop/interface/ < <saved-dump>` only when intentionally reverting that entire settings subtree.

Root installation backups are in `/var/lib/minimal-slate-backups/<timestamp>/`. The first installation had no previous minimal-slate theme or override. To undo this new SDDM selection, remove only `/etc/sddm.conf.d/90-minimal-slate.conf` with administrator approval; this returns to the previously selected theme at the next normal greeter start. If replacing an older override, restore its backed-up copy instead. The unused theme directory can remain harmlessly installed. Do not restart SDDM while work is open. Existing unrelated SDDM config takes precedence if later changed.

## Typography

Install JetBrainsMono Nerd Font before restoring this snapshot. Quickshell uses the same family for labels and icons, with 11 px secondary text, 12 px body text and 14 px headings. The fontconfig defaults cover sans-serif, monospace and system-ui. Fallback remains available for characters outside the font.

On a desktop with the Minimal Slate SDDM theme already installed, run `~/.config/quickshell/minimal/scripts/finish-fonts.sh` from a normal user terminal. It saves the old desktop preferences and greeter files, updates the three desktop font settings and uses sudo for the two system files. No display manager restart is needed.
