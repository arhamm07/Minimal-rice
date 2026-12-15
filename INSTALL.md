# Installed configuration and recovery

The repository root is the live Quickshell configuration at `~/.config/quickshell/minimal`. `config/` is an explicit, version-controlled snapshot of the installed application configurations, with paths relative to `~/.config`. It is not a backup directory needed at runtime. Edit the active application files in their normal locations and refresh the corresponding snapshot before committing.

## Locations

- Hyprland: `~/.config/hypr/hyprland.lua` and adjacent theme, scrolling, idle and lock files.
- Quickshell: repository root, loaded by `~/.config/systemd/user/minimal-shell.service`.
- Wallpaper: `~/Pictures/Wallpapers`, chosen image/mode in `~/.local/state/minimal-shell/wallpaper.json`.
- Shell and wallpaper services: regular files in `~/.config/systemd/user`, enabled under `graphical-session.target`.
- Lock helper: `~/.local/bin/minimal-lock`, source in `integration/minimal-lock`.
- Runtime: `~/.local/opt/quickshell-0.3.2-qt6.12.1`; see `integration/RUNTIME.md` for rebuilding. This installed executable and its libraries must NOT be deleted as backup files.
- SDDM: `/usr/share/sddm/themes/minimal-slate` and `/etc/sddm.conf.d/90-minimal-slate.conf`; source in `integration/`.

## Recovery on this machine

Clone into `~/.config/quickshell/minimal` only if that location is absent. Review the `config/` snapshot before copying its contents into `~/.config/`: it intentionally replaces matching application files. The monitor names, resolutions and workspace banks are specific to this machine. The active snapshot uses laptop scale 1.5; `integration/display-layout.lua` retains a separate earlier edited scale-1.25 snippet and is not loaded by the active compositor.

Restore `integration/minimal-lock` as executable `~/.local/bin/minimal-lock`. Keep or rebuild the matching runtime before starting the bar, and restore `~/.local/bin/qs` and `quickshell` to that installed binary if necessary. Add the guarded source line documented in `integration/apply-desktop.py` to `.zshrc` before Conda initialization for the prompt. No private shell startup file or credentials are published.

After reviewing/restoring configs:

```sh
systemctl --user daemon-reload
systemctl --user enable minimal-shell.service minimal-wallpaper.service hypridle.service
hyprctl reload config-only
systemctl --user restart minimal-shell.service minimal-wallpaper.service hypridle.service
```

The wallpaper service needs the chosen image and its saved state. Wallpapers, private credentials, network profiles, shell history, authentication data and runtime binaries are deliberately not in Git. Install the existing fonts/themes and other dependencies described in README.md and integration/RUNTIME.md on a different machine. This is a configuration repository, not a complete OS image or a universal unattended installer.

## Backup cleanup

At the user's request, obsolete rice backup directories and standalone `before-*` config copies are removed after the repository push is verified. Earlier documentation names those backups as historical evidence; do not assume those local paths still exist. Git history retains versioned configuration history. Re-running the appearance installers intentionally creates new safety backups. Never remove active runtime, wallpaper, system theme or state directories as part of backup cleanup.
