# Minimal Slate

My daily Arch Linux desktop, built with Hyprland and Quickshell.

![Minimal Slate with the split bar and control center open](docs/screenshots/hero.png)

I wanted to keep the desktop clear while I work. I can click the active workspace to open all the controls, or go straight to Wi-Fi, audio or battery from the bar. Clicking CPU or RAM shows which apps are using it. The clock opens a calendar with my daily checklist history.

The windows scroll horizontally. A single column takes the whole screen, and a second one splits the space in half. The wallpaper sets the accent across the shell, window borders, terminal and folder icons. I keep the background black.

[Setup and recovery](INSTALL.md) · [Widget gallery](#widget-gallery) · [Software](#software) · [Performance](#performance)

## Install on Arch

Start with a working Arch system, graphics drivers, internet, Git, Python and sudo access. The desktop uses Hyprland's Lua configuration and a UWSM session. I developed it with Hyprland 0.57.2 and Quickshell 0.3.2.

Run these commands as your regular user. The checkout doubles as the running shell configuration, so keep it at this path.

```bash
git clone https://github.com/arhamm07/Minimal-rice.git ~/.config/quickshell/minimal
cd ~/.config/quickshell/minimal
./install.sh
```

**The first run is a preview.** Read the file and package list, then choose one of these commands.

```bash
./install.sh --apply                            # Lean desktop
./install.sh --with swayimg,mpv,kooha --apply   # Include media tools
```

If a file conflicts, the installer stops. Review [how backups work](INSTALL.md#existing-files) before using `--replace`. Your monitor layout stays local. A new machine uses automatic display detection. Setup leaves boot, drivers, system services and the login screen alone.

Sign out, choose **Hyprland (UWSM)** and press **Super + Space** for the launcher. Put your own images in `~/Pictures/Wallpapers` and press **Super + Shift + W** to pick one. Choose Sage in the picker if you prefer a fixed accent.

## Widget gallery

![Split bar showing workspaces, resource use, clock and device controls](docs/screenshots/bar.png)

I captured the Quickshell widgets and GTK screenshot editor offscreen with my wallpaper and sample data. Click any image to see it at full size.

| Control center · active workspace | App usage · CPU or RAM |
| --- | --- |
| ![Control center with caffeine and brightness](docs/screenshots/controls.png) | ![CPU and memory by app](docs/screenshots/stats.png) |
| **Wi-Fi** | **Bluetooth** |
| ![Wi-Fi network picker](docs/screenshots/wifi.png) | ![Bluetooth devices](docs/screenshots/bluetooth.png) |
| **Volume** | **Battery** |
| ![Output, microphone and per-app audio controls](docs/screenshots/volume.png) | ![Battery health and time remaining](docs/screenshots/battery.png) |
| **Daily tasks · Super + T** | **Calendar · clock** |
| ![Recurring tasks that reset at midnight](docs/screenshots/planner.png) | ![Calendar and task history](docs/screenshots/calendar.png) |
| **Wallpaper · Super + Shift + W** | **Notifications · Super + N** |
| ![Wallpaper preview and accent picker](docs/screenshots/wallpaper.png) | ![Notification history](docs/screenshots/history.png) |
| **Shortcut search · Super + /** | **Session menu** |
| ![Searchable shortcuts](docs/screenshots/shortcuts.png) | ![Lock, log out, restart and shut down](docs/screenshots/power.png) |
| **Window switcher · Alt + Tab** | **Workspace overview · Super + D** |
| ![Recent windows with application icons](docs/screenshots/switcher.png) | ![Search open windows by workspace](docs/screenshots/overview.png) |
| **Clipboard · Super + H** | **Screenshot editor · Print** |
| ![Clipboard history with image previews](docs/screenshots/clipboard.png) | ![Crop, annotate, highlight or redact before saving](docs/screenshots/editor.png) |

## Software

| Included by default | What I use it for |
| --- | --- |
| Hyprland, UWSM, Quickshell | Window management, session, bar and widgets |
| Foot, Fuzzel, Thunar | Terminal, launcher and files, including ZIP actions |
| Hypridle, Hyprlock | Lock after 10 minutes and turn displays off after 15 |
| Grim, Slurp, GTK, Python Cairo | Crop, draw, highlight, redact and rename screenshots before saving |
| PipeWire, WirePlumber, NetworkManager, BlueZ | Sound and device controls |
| swaybg, ImageMagick, Papirus, JetBrains Mono Nerd Font | Wallpaper, colors, icons and type |

### Optional apps

Use `./install.sh --list-apps` for exact package names. You can add extras later.

| Flag value | Adds |
| --- | --- |
| `swayimg` | Image viewer |
| `mpv` | Video player and matching controls |
| `kooha` | Screen recorder and Super + O |
| `clipboard` | Search text and preview images with Super + H. Super + Shift + H asks before clearing history. |
| `archive` | Thunar archive plugin and File Roller |
| `fastfetch` | Terminal system summary |
| `zsh` | Zsh and prompt file. Your login shell stays as it is. |
| `ty` | Python type checker |

I install these separately for my own work.

| Work | Apps |
| --- | --- |
| Browsing | Helium for daily use, Zen for client work |
| Development | Wu, Vim, Codex, nteract |
| Documents and conversion | Wordcraft, PDFcraft, Panoply |
| Calls | Zoom |

## Performance

I [measured Quickshell](measurements/polished.json) over 65 seconds with two displays. These figures cover the shell process alone. The gallery uses example values. Memory and CPU usage vary with the build, displays and open widgets.

| Measurement | Recorded value |
| --- | ---: |
| Average CPU usage (one core = 100%) | 0.25% |
| Memory with shared pages divided between processes (PSS) | 155.6 MiB |
| Resident memory including shared pages (RSS) | 286.6 MiB |

## Everyday shortcuts

| Keys | Action |
| --- | --- |
| Super + Return / Super + E | Open Foot / Thunar |
| Super + 1 through 0 | Switch to workspace 1 through 10. Add Shift to move the window. |
| Super + arrows | Move focus |
| Alt + Tab / Alt + Shift + Tab | Cycle recent windows forward / backward. Release Alt to focus. |
| Super + D | Search open windows grouped by workspace |
| Super + / | Browse shortcuts by category or search keys and actions |
| Super + Shift + W | Preview wallpapers with ↑ and ↓, then apply with a short fade |
| Print / Shift + Print / Super + Print | Capture a region / window / display. Cancel the preview to discard it. |
| Super + Shift + N | Toggle Do Not Disturb |
| Super + L / Super + M | Lock / log out |

Click the volume icon for output selection, microphone gain and per-stream volume. See the [workflow guide](integration/WORKFLOW.md) for editing screenshots and using clipboard history.

Edit `~/.config/hypr/keybinds.lua` for your own shortcuts. Run `hyprctl reload config-only` to load them.

## Uninstall

Run `./uninstall.sh` to preview recovery and `./uninstall.sh --apply` to restore the previous setup. Packages stay installed by default. See [removing individual apps](INSTALL.md#remove-apps-or-restore-the-desktop) for selective removal and package cleanup.
