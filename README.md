# Minimal Slate

My daily Arch Linux desktop, built with Hyprland and Quickshell.

![Ember split bar and control center with segmented volume and brightness sliders](docs/screenshots/ember-hero.png)

I wanted to keep the desktop clear while I work. I can click the active workspace to open all the controls, or go straight to Wi-Fi, audio or battery from the bar. Clicking CPU or RAM shows which apps are using it. The clock opens a calendar with my daily checklist history.

The windows scroll horizontally. A single column takes the whole screen, and a second one splits the space in half. The wallpaper sets the accent across the shell, window borders, terminal and folder icons. I keep the background black.

[Setup and recovery](INSTALL.md) · [Widget gallery](#widget-gallery) · [My apps](#my-apps) · [Keybinds](#keybinds) · [Performance](#performance)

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

![Split bar showing workspaces, resource use, clock and device controls](docs/screenshots/ember-bar.png)

The circle marks the active workspace. Brighter numbers have windows open and dim ones are empty. I use the same segmented scale for the volume and brightness keys as in the control center.

I captured the widgets offscreen with sample data. Click an image to see it at full size.

| Control center · active workspace | App usage · CPU or RAM |
| --- | --- |
| ![Control center with caffeine and brightness](docs/screenshots/ember-controls.png) | ![CPU and memory by app](docs/screenshots/ember-stats.png) |
| **Wi-Fi** | **Bluetooth** |
| ![Wi-Fi network picker](docs/screenshots/ember-wifi.png) | ![Bluetooth devices](docs/screenshots/ember-bluetooth.png) |
| **Volume** | **Battery** |
| ![Output, microphone and per-app audio controls](docs/screenshots/ember-volume.png) | ![Battery health and time remaining](docs/screenshots/ember-battery.png) |
| **Volume and brightness keys** | **Timed notification** |
| ![Volume indicator at 62 percent](docs/screenshots/ember-level.png) | ![Notification with time remaining](docs/screenshots/ember-toast.png) |
| **Daily tasks · Super + T** | **Calendar · clock** |
| ![Recurring tasks that reset at midnight](docs/screenshots/ember-planner.png) | ![Calendar and task history](docs/screenshots/ember-calendar.png) |
| **Wallpaper · Super + Shift + W** | **Notifications · Super + N** |
| ![Wallpaper preview and accent picker](docs/screenshots/ember-wallpaper.png) | ![Notification history](docs/screenshots/ember-history.png) |
| **Shortcut search · Super + /** | **Session menu** |
| ![Searchable shortcuts](docs/screenshots/ember-shortcuts.png) | ![Lock, log out, restart and shut down](docs/screenshots/ember-power.png) |
| **Window switcher · Alt + Tab** | **Workspace overview · Super + D** |
| ![Recent windows with application icons](docs/screenshots/ember-switcher.png) | ![Search open windows by workspace](docs/screenshots/ember-overview.png) |
| **Clipboard · Super + H** | **Screenshot editor · Print** |
| ![Clipboard history with image previews](docs/screenshots/ember-clipboard.png) | ![Crop, annotate, highlight or redact before saving](docs/screenshots/ember-editor.png) |

### Ridgeline lock and login screens

When I change wallpapers, the mountains keep their shape and take on the new accent color. Hyprlock uses a cached image. The optional SDDM theme reads the same accent without needing access to my home directory.

| Lock screen · Hyprlock | Login screen · SDDM |
| --- | --- |
| ![Ridgeline lock screen with a 12-hour clock and unlock prompt above the mountains](docs/screenshots/ridgeline-lock.png) | ![Ridgeline login screen with a password field and session selector](docs/screenshots/ridgeline-login.png) |

The installer sets up Hyprlock and leaves your login screen alone. See the [theme guide](integration/APPEARANCE.md#ridgeline) for details.

## Software

| Included by default | What I use it for |
| --- | --- |
| Hyprland, UWSM, Quickshell | Window management, session, bar and widgets |
| Foot, Fuzzel, Thunar | Terminal, launcher and files, including ZIP actions |
| Hypridle, Hyprlock | Lock after 10 minutes and turn displays off after 15 |
| Grim, Slurp, GTK, Python Cairo | Crop, draw, highlight, redact and rename screenshots before saving |
| PipeWire, WirePlumber, NetworkManager, BlueZ | Sound and device controls |
| swaybg, ImageMagick, Papirus, JetBrains Mono Nerd Font | Wallpaper, colors, icons and type |

## My apps

I use Helium for everyday browsing and keep Zen for client work. For media, I usually open a recording from Kooha straight in mpv.

The last column shows what you get on a fresh install. Use `./install.sh --list-apps` for package names or combine extras with `./install.sh --with swayimg,mpv,kooha --apply`.

| App | What I use it for | Installation |
| --- | --- | --- |
| Foot | Terminal | Included |
| Fuzzel | Launching apps | Included |
| Thunar | File management and ZIP actions | Included |
| File Roller | Additional archive formats in Thunar | `--with archive` |
| Cliphist | Text and image history in Quickshell | `--with clipboard` |
| Zsh | Interactive shell and prompt | `--with zsh` |
| Fastfetch | System summary in the terminal | `--with fastfetch` |
| Swayimg | Viewing images | `--with swayimg` |
| mpv | Playing videos and screen recordings | `--with mpv` |
| Kooha | Recording the screen | `--with kooha` |
| ty | Python type checking | `--with ty` |
| Helium | Daily browsing | Separate |
| Zen | Client work | Separate |
| Winc | Code editing and Jupyter notebooks (with the `winc.ipynb` plugin) | Separate |
| Ruff | Python linting and formatting on save in Winc | Separate |
| rumdl | Markdown linting and formatting on save in Winc | Separate |
| Vim | Quick edits in the terminal | Separate |
| Codex | Coding assistance | Separate |
| WordCraft | Documents | Separate |
| PdfCraft | Reading and editing PDFs | Separate |
| GridCraft | Spreadsheets | Separate |
| DeckCraft | Presentations | Separate |
| ArtCraft Launcher | Managing the Craft apps | Separate |
| Panoply | Converting and compressing files | Separate |
| Zoom | Calls and meetings | Separate |

## Keybinds

**Super** is the Windows key. Press **Super + /** to search the shortcuts on your machine. The table includes my personal app bindings so you can copy the ones you want. Installing an app separately leaves its shortcut up to you.

| Keys | Action | Available with |
| --- | --- | --- |
| Super + Space | Open Fuzzel | Default |
| Super + Enter | Open Foot | Default |
| Super + E | Open Thunar | Default |
| Super + / | Search shortcuts by key, action or category | Default |
| Super + T | Open daily tasks | Default |
| Super + Shift + W | Open the wallpaper picker. Use ↑ and ↓ to preview, then choose Apply. | Default |
| Super + N | Open notification history | Default |
| Super + Shift + N | Toggle Do Not Disturb | Default |
| Alt + Tab | Cycle recent windows. Release Alt to focus or press Escape to cancel. | Default |
| Alt + Shift + Tab | Cycle windows in reverse | Default |
| Super + D | Search open windows by workspace | Default |
| Super + Tab | Return to the previous workspace | Default |
| Super + 1–9, 0 | Switch workspaces. Zero selects workspace 10. | Default |
| Super + Shift + 1–9, 0 | Move the focused window to a workspace | Default |
| Super + arrows | Move focus in the chosen direction | Default |
| Super + Q | Close the focused window | Default |
| Super + V | Toggle floating | Default |
| Super + F | Toggle fullscreen | Default |
| Super + Shift + P | Toggle pseudotiling | Default |
| Super + left / right mouse drag | Move / resize a window | Default |
| Super + S | Show or hide the scratchpad | Default |
| Super + Shift + S | Send a window to the scratchpad | Default |
| Super + Alt + ← / → | Focus the monitor on the left / right | Default |
| Super + Alt + Shift + ← / → | Move the window to the monitor on the left / right | Default |
| Print | Select a region for a screenshot | Default |
| Shift + Print | Capture the active window area | Default |
| Super + Print | Capture the focused display | Default |
| Volume up / down | Adjust output volume by 5% | Default |
| Speaker mute / microphone mute | Toggle the corresponding audio device | Default |
| Play, pause, previous, next | Control media playback | Default |
| Brightness up / down | Adjust screen brightness | Default |
| Super + L | Lock the session | Default |
| Super + M | Log out immediately | Default |
| Super + O | Open Kooha | `--with kooha` |
| Super + H | Search clipboard history. Enter copies the selection. | `--with clipboard` |
| Super + Shift + H | Ask before clearing clipboard history | `--with clipboard` |
| Super + B | Open Helium | Personal |
| Super + C | Open Winc | Personal |
| Super + W | Open WordCraft | Personal |
| Super + P | Open PdfCraft | Personal |
| Super + A | Open Panoply | Personal |
| Super + Z | Open Zoom | Personal |

Click the volume icon for output selection, microphone gain and per-stream volume. See the [workflow guide](integration/WORKFLOW.md) for editing screenshots and using clipboard history.

Edit `~/.config/hypr/keybinds.lua` for your own shortcuts. Run `hyprctl reload config-only` to load them.

## Performance

I measured Quickshell on two displays for 65 seconds per run. CPU is the average share of one core. The memory readings come from the end of each run. PSS divides shared memory between processes, while RSS counts each shared page in full.

| Desktop | CPU | PSS | RSS |
| --- | ---: | ---: | ---: |
| Before Ember | 0.25% | 155.6 MiB | 286.6 MiB |
| Ember 8e5ea91 | 0.40% | 131.1 MiB | 245.3 MiB |
| Ember with the latest changes | 0.54% | 124.0 MiB | 241.1 MiB |

The [original measurement](measurements/polished.json) came from an earlier session. In the [two Ember runs](measurements/ember.json), CPU went up slightly and memory came down. Other apps and cached data varied, so I wouldn't attribute that difference to the theme alone.

## Uninstall

Run `./uninstall.sh` to preview recovery and `./uninstall.sh --apply` to restore the previous setup. Packages stay installed by default. See [removing individual apps](INSTALL.md#remove-apps-or-restore-the-desktop) for selective removal and package cleanup.
