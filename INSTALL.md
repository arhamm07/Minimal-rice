# Installed configuration and recovery

The repository root is the live Quickshell configuration at `~/.config/quickshell/minimal`. `config/` is an explicit, version-controlled snapshot of the installed application configurations, with paths relative to `~/.config`. It is not a backup directory needed at runtime. Edit the active application files in their normal locations and refresh the corresponding snapshot before committing.

## Fresh Arch setup

Use a regular account on Arch with a working user session bus. Clone only if the destination is empty.

```sh
git clone https://github.com/arhamm07/Minimal-rice.git ~/.config/quickshell/minimal
cd ~/.config/quickshell/minimal
python3 scripts/install.py
```

The preview lists packages, files, desktop preferences and services. Install missing packages using the command it prints. Check that your Hyprland supports Lua and your Quickshell build matches Qt. The installer uses an executable `~/.local/bin/qs` if available. Otherwise it creates a small wrapper around Arch’s `/usr/bin/qs`. Review personal app shortcuts in `config/hypr/keybinds.lua`. The installer leaves existing Zsh startup files alone. To use the prompt in your own setup, source `~/.config/zsh/minimal-prompt.zsh` from .zshrc.

Run `python3 scripts/install.py --apply` when ready. Files that differ stop the install before writing. After reviewing those files, add `--replace` to allow backed-up replacements. Displays default to automatic placement. Add `--dock` to both commands only for the original HDMI-A-1 and eDP-1 setup. The installer leaves boot, SDDM, system services and clipboard history alone.

Save the backup path and previous preference values printed during installation. To undo file changes, use the rollback command below before changing wallpaper or editing files. To undo session changes, disable only newly enabled services with `systemctl --user disable minimal-shell.service hypridle.service hyprpolkitagent.service`, run `systemctl --user daemon-reload`, and restore each previous preference with `gsettings set org.gnome.desktop.interface KEY VALUE`.

Choose Hyprland (UWSM) at your next login. Add images to `~/Pictures/Wallpapers` and press **Super+Shift+W**. The picker updates both local Breeze-based GTK themes and switches between them so open windows can reload colors. A new session clears an old GTK_THEME override. Apps with private themes can ignore this change. Foot reads its wallpaper palette from `~/.config/foot/minimal-slate.ini`.

## Locations

- Hyprland: `~/.config/hypr/hyprland.lua` loads `monitors.lua`, `settings.lua`, `minimal-theme.lua` and `keybinds.lua`. Hypridle and Hyprlock read their own configuration files.
- Quickshell: repository root, loaded by `~/.config/systemd/user/minimal-shell.service`.
- Install `imagemagick` for wallpaper colors. Sage works without it.
- Wallpaper: `~/Pictures/Wallpapers`, chosen image/mode in `~/.local/state/minimal-shell/wallpaper.json`.
- Shell and wallpaper services: regular files in `~/.config/systemd/user`, enabled under `graphical-session.target`.
- Lock helper: `~/.local/bin/minimal-lock`, source in `integration/minimal-lock`.
- Runtime: `~/.local/opt/quickshell-0.3.2-qt6.12.1`; see `integration/RUNTIME.md` for rebuilding. This installed executable and its libraries must NOT be deleted as backup files.
- SDDM: `/usr/share/sddm/themes/minimal-slate` and `/etc/sddm.conf.d/90-minimal-slate.conf`; source in `integration/`.

## Recovery

Use a normal user account. The service expects an executable `~/.local/bin/qs`. See [RUNTIME.md](integration/RUNTIME.md) for the optional local build. The raw snapshot restores the original monitor layout. Use the installer above to keep automatic placement. Review the two display names, resolutions and scaling in `config/hypr/monitors.lua` before installing on a different machine.

For a fresh checkout only, when the destination does not exist, run
```sh
git clone https://github.com/arhamm07/Minimal-rice.git ~/.config/quickshell/minimal
```

From an existing or fresh checkout, preview the exact files that would change
```sh
cd ~/.config/quickshell/minimal
python3 scripts/restore.py
```

Review [the file list](integration/snapshot-files.txt). The restore replaces those application files in full, including `uwsm/env`, and installs the executable lock helper. Merge personal overrides first. Close Thunar before replacing its preferences. The Qt snapshots contain an `@HOME@` placeholder, so use the restore command instead of copying the tree.

```sh
python3 scripts/restore.py --apply
```

Save the printed backup path. Each changed file or symlink is backed up under `~/.local/state/minimal-slate/restore-*`. A second run skips matching files. The command does not start services or install packages.

To undo a restore, substitute the printed backup directory in this command
```sh
python3 scripts/restore.py --undo ~/.local/state/minimal-slate/restore-EXAMPLE
```

Rollback preserves newer edits by stopping before it overwrites them. It restores previous files and removes files newly created by that restore. It does not roll back the Git checkout, service enablement or optional icon changes.

## Thunar and file chooser sidebars

The GTK 3 and GTK 4 stylesheets set black text on sage for hovered and selected locations in Open and Save dialogs. Thunar uses the same colors for selected folders. Reopen affected applications after restoring the styles. If a portal dialog keeps the old colors, close open file dialogs and run `systemctl --user restart xdg-desktop-portal-gtk.service`.

The fresh installer merges **Compress to ZIP** and **Extract Here** into `~/.config/Thunar/uca.xml` and installs `~/.local/bin/thunar-extract-zip` when needed. It skips actions with an existing name or ID. Close Thunar first and review the preview before allowing replacements. The new compression action creates numbered archives when a name is taken. Extraction creates a separate directory per ZIP and skips password-protected archives. The regular snapshot restore leaves custom actions alone.

The installer enables `hyprpolkitagent.service` for graphical administrator prompts. Use one authentication agent per session. The installer leaves the system TPM settings alone.

If an old Filee installation left a **Convert with Filee** entry, remove it under **Edit → Configure custom actions** in Thunar.

## Optional integrations

- Install Papirus-Dark, then run `python3 integration/sage-folders.py` to install folder icons in your current accent. The installer defaults to Sage, keeps custom icons and writes only to `~/.local/share/icons/Papirus-Dark/`.
- Restore the local `qs` and `quickshell` links as described in [RUNTIME.md](integration/RUNTIME.md). For the optional shell prompt, see `integration/apply-desktop.py`.
- Enable the bar and idle service after checking dependencies. Enable wallpaper support once you have a saved wallpaper selection.

```sh
systemctl --user daemon-reload
systemctl --user enable --now minimal-shell.service hypridle.service hyprpolkitagent.service
systemctl --user enable minimal-wallpaper.service
hyprctl reload config-only
```

Clipboard history is opt-in. Review [privacy limits and controls](integration/WORKFLOW.md) before enabling it with `systemctl --user enable --now minimal-clipboard.service`.

The snapshot excludes clipboard contents, screenshots, wallpaper choices, credentials, shell history, network profiles, runtime binaries and system-level changes. SDDM and boot settings are outside the restore operation.

## Optional login settings

Super+M and the power menu use `scripts/logout.sh`. Keep it executable in the checkout. It calls `uwsm stop` for a managed compositor and asks Hyprland to exit for a direct launch.

The following two options are independent. Run commands from the repository root. Check for existing local overrides before installing either file. Reboot after installing or removing an option.

### Login colors

For an existing Minimal Slate SDDM installation, review `integration/login-colors.py` and `integration/sddm-minimal-slate/Main.qml`. From the repository, run this once as the desktop user.

```sh
accent=$(python3 -c 'from pathlib import Path; from scripts import palette; c=palette.current(Path.home()); print("sage" if c==palette.SAGE else c["accent"])')
sudo /usr/bin/python3 -I integration/login-colors.py "$accent"
```

Save the printed backup path. The installer grants your account write access to the dedicated `theme.conf.user` file with setfacl. The greeter accepts a six-digit hex accent and falls back to Sage. Apply and Undo update the colors for everyone at the next login. No wallpaper path or image is shared. Avoid restarting SDDM during an active session.

To revert, restore Main.qml from the printed backup under `/var/lib/minimal-slate-backups/colors-*` to `/usr/share/sddm/themes/minimal-slate/` as administrator. Restore theme.conf.user with its ACL if present in that backup, or remove only the new theme.conf.user if it was absent.

### Wayland greeter

Install Weston with its kiosk shell and Qt 6 Wayland support first. On Arch, the packages are `weston` and `qt6-wayland`. This changes how SDDM runs the greeter and keeps the selected theme.

```sh
sudo install -Dm644 integration/99-minimal-slate-wayland.conf /etc/sddm.conf.d/99-minimal-slate-wayland.conf
```

If the greeter fails, switch to a text console with Ctrl+Alt+F3, sign in, remove the override with `sudo rm /etc/sddm.conf.d/99-minimal-slate-wayland.conf` and reboot.

### Hardware-specific DP-1 workaround

Skip this on other machines or if you use DisplayPort hotplug. On the tested Intel UHD 620 laptop, probing unused DP-1 repeatedly delayed login. This one-shot service checks the GPU and connector before SDDM starts. When DP-1 is disconnected and disabled, it turns off detection for the rest of that boot. A display attached to DP-1 later may go undetected.

```sh
sudo install -Dm644 integration/minimal-dp1.service /etc/systemd/system/minimal-dp1.service
sudo systemctl daemon-reload
sudo systemctl enable minimal-dp1.service
```

After reboot, check `journalctl -b -u minimal-dp1.service`. To restore automatic detection, run the following commands and reboot.

```sh
sudo systemctl disable minimal-dp1.service
sudo rm /etc/systemd/system/minimal-dp1.service
sudo systemctl daemon-reload
```

## Local backup

From the repository, run `python3 scripts/restore.py --backup` to save the installed snapshot files, Thunar actions and ZIP helper, live shell QML, JavaScript, Python helpers and the logout script in a private archive under `~/.local/state/minimal-slate/`. Keep local backups out of Git. Inspect and extract into a temporary directory before copying back selected files.

```sh
backup=$(python3 scripts/restore.py --backup)
preview=$(mktemp -d)
tar -xzf "$backup" -C "$preview"
printf '%s\n' "$preview"
```

Running `python3 scripts/restore.py` alone previews differences from the repository snapshot. The `--undo` option takes a restore transaction directory, not a tar archive.
