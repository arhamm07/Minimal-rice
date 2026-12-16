# Installed configuration and recovery

The repository root is the live Quickshell configuration at `~/.config/quickshell/minimal`. `config/` is an explicit, version-controlled snapshot of the installed application configurations, with paths relative to `~/.config`. It is not a backup directory needed at runtime. Edit the active application files in their normal locations and refresh the corresponding snapshot before committing.

## Locations

- Hyprland: `~/.config/hypr/hyprland.lua` loads `monitors.lua`, `settings.lua`, `minimal-theme.lua` and `keybinds.lua`. Hypridle and Hyprlock read their own configuration files.
- Quickshell: repository root, loaded by `~/.config/systemd/user/minimal-shell.service`.
- Wallpaper: `~/Pictures/Wallpapers`, chosen image/mode in `~/.local/state/minimal-shell/wallpaper.json`.
- Shell and wallpaper services: regular files in `~/.config/systemd/user`, enabled under `graphical-session.target`.
- Lock helper: `~/.local/bin/minimal-lock`, source in `integration/minimal-lock`.
- Runtime: `~/.local/opt/quickshell-0.3.2-qt6.12.1`; see `integration/RUNTIME.md` for rebuilding. This installed executable and its libraries must NOT be deleted as backup files.
- SDDM: `/usr/share/sddm/themes/minimal-slate` and `/etc/sddm.conf.d/90-minimal-slate.conf`; source in `integration/`.

## Recovery

Use a normal user account. Install the runtime described in [RUNTIME.md](integration/RUNTIME.md) first. The service expects a specific user-local Quickshell build. Review the two display names, resolutions and scaling in `config/hypr/monitors.lua` before installing on a different machine.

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

## Optional integrations

- Install Papirus-Dark, then run `python3 integration/sage-folders.py` for sage folder icons. It creates user-local SVG overrides and stops on conflicting files.
- Restore the local `qs` and `quickshell` links as described in [RUNTIME.md](integration/RUNTIME.md). For the optional shell prompt, see `integration/apply-desktop.py`.
- Enable the bar and idle service after checking dependencies. Enable wallpaper support once you have a saved wallpaper selection.

```sh
systemctl --user daemon-reload
systemctl --user enable --now minimal-shell.service hypridle.service
systemctl --user enable minimal-wallpaper.service
hyprctl reload config-only
```

Clipboard history is opt-in. Review [privacy limits and controls](integration/WORKFLOW.md) before enabling it with `systemctl --user enable --now minimal-clipboard.service`.

The snapshot excludes clipboard contents, screenshots, wallpaper choices, credentials, shell history, network profiles, runtime binaries and system-level changes. SDDM and boot settings are outside the restore operation.

## Local backup

From the repository, run `python3 scripts/restore.py --backup` to save the installed snapshot files, live shell QML, JavaScript and Python helpers in a private archive under `~/.local/state/minimal-slate/`. Keep local backups out of Git. Inspect and extract into a temporary directory before copying back selected files.

```sh
backup=$(python3 scripts/restore.py --backup)
preview=$(mktemp -d)
tar -xzf "$backup" -C "$preview"
printf '%s\n' "$preview"
```

Running `python3 scripts/restore.py` alone previews differences from the repository snapshot. The `--undo` option takes a restore transaction directory, not a tar archive.
