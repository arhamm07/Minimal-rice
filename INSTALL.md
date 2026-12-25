# Installing and restoring Minimal Slate

[Desktop preview and software list](README.md)

## Before you start

Use an up-to-date Arch installation with working graphics and networking. Sign in as the user who will run the desktop. You need a working systemd user session and D-Bus. If you already use Hyprland, a second user account is an easy way to try the layout.

```bash
sudo pacman -S --needed git python
git clone https://github.com/arhamm07/Minimal-rice.git ~/.config/quickshell/minimal
cd ~/.config/quickshell/minimal
./install.sh --list-apps
./install.sh
```

The scripts preview changes until you pass `--apply`. Run them without sudo. Only package transactions use sudo. The installer uses pacman and respects an existing executable at `~/.local/bin/qs`.

## Choose your apps

Pick one setup. Repeat the same command with `--apply` once the preview looks right.

```bash
./install.sh
./install.sh --with swayimg,mpv,kooha
./install.sh --with all --without clipboard,zsh
```

Selections carry over. For example, running `./install.sh --with archive --apply` later adds archive support alongside your earlier choices. Exclusions take precedence. Use `--without all` to return to the lean selection.

## Existing files

The preview lists files it would create or replace. On a conflict, compare the active file with the corresponding template under [config](config). To accept all listed replacements and back up the originals, repeat your chosen command with both flags.

```bash
./install.sh --with mpv --replace --apply
```

Backups live under `~/.local/state/minimal-slate/restore-*`. Keep `installation.json` in the same state directory. It records the originals, installed file hashes, package choices, user service state and desktop preferences. Keep your own backup of important configs as well.

The installer preserves an existing `~/.config/hypr/monitors.lua`. Adjust that file for your own displays. The repository supplies no fixed connectors, workspace assignments, driver options, boot parameters or display manager changes.

## First login

Select **Hyprland (UWSM)** at login. Super + Return opens Foot. Super + / shows the shortcuts. Add images to `~/Pictures/Wallpapers`, then press Super + Shift + W. Applying a wallpaper enables the user wallpaper service.

The installer enables the shell, Hypridle and the polkit agent for the next session. The clipboard service is optional. GTK preferences affect other desktops under this account too. Wi-Fi and Bluetooth need working system services. External brightness needs compatible hardware and DDC access that you configure locally.

If the bar is missing, check the session and shell logs.

```bash
hyprctl configerrors
systemctl --user status minimal-shell.service
journalctl --user -u minimal-shell.service -b -n 40
~/.local/bin/qs --version
```

## Remove apps or restore the desktop

Run these from `~/.config/quickshell/minimal`. Each example previews a different choice. Append `--apply` to the one you want.

```bash
./uninstall.sh --apps kooha,mpv
./uninstall.sh --apps kooha,mpv --remove-packages
./uninstall.sh
./uninstall.sh --remove-packages
```

The first command removes the selected integrations. The second also asks pacman to remove eligible optional packages. The last two restore the full desktop. Package cleanup includes previously deselected extras still recorded as installed by this setup. Core packages, dependencies and pre-existing packages stay installed. Decide on package cleanup before completing a full uninstall, which removes the installation record.

Full recovery restores backed-up files, removes unchanged files created by setup and reverts recorded preferences and service changes. It keeps later edits and prints the original backup location. If you edited keybindings, check for leftover optional shortcuts. The checkout, wallpapers, planner data and backups remain available.

Sign out and back in to finish. If installation stopped midway, review `./uninstall.sh` before retrying. Without an installation record the uninstaller leaves the desktop alone.
