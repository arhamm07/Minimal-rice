# Minimal Slate

A keyboard-first Hyprland desktop with a lightweight Quickshell bar, native scrolling columns and wallpaper-based colors with an optional Sage palette. [Restore the dotfiles](INSTALL.md) or [browse keyboard shortcuts](integration/WORKFLOW.md).

![Minimal Slate bar and keyboard-driven session menu](docs/screenshots/session.png)

The bar shows the workspaces on each monitor. Plug in HDMI to split workspaces 1–5 and 6–10 across displays. Disconnect it to keep all ten on the laptop. Press **Super+Space** to launch an app, **Super+H** for clipboard history or **Super+N** for notifications.

<details>
<summary>SDDM login screen</summary>

![Minimal Slate login screen with clock, session selector and power controls](docs/screenshots/login.png)

</details>

Both previews use the release QML rendered offscreen with sample data.

## Getting started

Read the [installation and rollback guide](INSTALL.md) before applying the snapshot. The configuration targets Arch Linux, Hyprland with Lua, UWSM and Quickshell. Install JetBrainsMono Nerd Font for both labels and icons. The installer defaults to automatic display detection and uses an existing local qs executable or the Arch package.

Preview the files that would change without installing them.

```sh
git clone https://github.com/arhamm07/Minimal-rice.git ~/.config/quickshell/minimal
cd ~/.config/quickshell/minimal
python3 scripts/install.py
```

Skip the clone if the checkout already exists. On a fresh system, review the preview and run `python3 scripts/install.py --apply`. Clipboard history is optional. Read the [privacy notes](integration/WORKFLOW.md) before enabling it.

## Runtime compatibility

The active service runs upstream Quickshell 0.3.2 rebuilt against the installed Qt 6.12.1. Fresh runtime logs have no Qt-version mismatch warning. Runtime location: `~/.local/opt/quickshell-0.3.2-qt6.12.1/bin/quickshell`; user commands `~/.local/bin/qs` and `~/.local/bin/quickshell` point there.

The distribution package in `/usr/bin/` remains unchanged as a fallback. Explicitly running that old binary can still show its original warning. **Rebuild the local runtime after future Qt updates.** This is user-local software, not an automatically updated pacman replacement. Build provenance, flags, isolated tooling and rollback are in `integration/RUNTIME.md`.

## Design and overhead
- Split is the default. Each display uses one 30-pixel layer surface with three opaque groups and 6-pixel outer gaps. The groups share 42 logical pixels of reserved height, including the space below. Clicks pass through the gaps. The clock stays centered as status indicators appear.
- To restore the original continuous bar, set `readonly property bool splitBar: false` in `Theme.qml`. Set it back to `true` for Split. Both layouts use the same widgets, services and wallpaper palette.
- Bar glyphs, including the notification bell, come from the existing JetBrainsMono Nerd Font. No icon theme, images, new font package or icon subprocess was added to the bar.
- Shared live palette in `Theme.qml`, existing JetBrainsMono Nerd Font, consistent focus/hover states, compact workspace pills, thin dividers, flat controls, no shadows or blur.
- No continuous animation, visualizer, resident theme generator, weather requests, background wallpaper scanning, or shell-command polling loops.
- Shared native Hyprland IPC, PipeWire, UPower, Networking services, and one minute-precision clock. CPU/RAM use one shared timer (5 seconds on AC or 15 seconds on battery after the first CPU reading) with native asynchronous reads of `/proc/stat` and `/proc/meminfo`, not subprocess polling. CPU is aggregate busy time since the previous sample (iowait treated as idle); RAM is `(MemTotal - MemAvailable)` in GiB, so reclaimable cache is not mislabeled as used. The first CPU percentage appears after five seconds.
- One root-owned LazyLoader creates only the active popup. Closing destroys the contents and compositor surface. Qt libraries, allocator and GPU caches can retain memory afterward, so this is not a guarantee that RSS returns to cold-start levels.
- A chosen wallpaper uses one static `swaybg` process. The short-lived Python helper execs swaybg, leaving no resident Python wrapper. Both shell and wallpaper overhead must be counted.

## Bar controls
| Area | Action |
|---|---|
| Workspace pills | Click the active workspace to toggle the centered control center. Other pills switch workspaces. |
| Clock | Toggle calendar. Day and time update at minute precision. |
| Coffee cup | Appears on every monitor while Caffeine is on. Click to turn it off and resume idle timers. |
| Bell | Toggle Do Not Disturb (critical notices still appear). Right-click to dismiss all. |
| Network status | Open Wi-Fi networks. |
| Bluetooth | Open Bluetooth settings and devices. |
| Volume | Click for the volume slider, right-click to mute or unmute, scroll in 5% steps up to 100%. |
| Battery | Click for charge, status, time estimate, power, stored energy and health when available. Hidden when absent. |
| CPU / RAM | Click CPU or RAM to rank your running apps by that metric. Click either column heading to change the sort order. |
| Super+/ | Search shortcut names and keys. Escape closes the panel. |
| Super+Shift+W | Toggle wallpaper picker on the focused display. No wallpaper button on the bar. |
| Power icon | Open lock/logout/reboot/shutdown menu. |

Escape, Close, and outside-click focus handling dismiss popups. Real Escape delivery was tested on the six original popup types. Tab navigation is available in Qt controls; full manual pointer/keyboard traversal remains an acceptance item.

## App usage

The popup runs one Python helper while open. It groups your processes by executable name, using process names for common interpreters. CPU time is sampled over the last interval as a share of all logical CPUs. RAM sums resident memory (RSS), which can count shared pages more than once. Background services owned by your user are included. The panel reads Linux process counters without collecting command arguments or writing a history.

The sampler scans `/proc` once per update using `os.scandir`. It skips its own PID, other users and processes that disappear mid-scan. In a local test with 200 simulated process directories, the median CPU time for one scan fell from 7.83 ms to 3.66 ms across 60 warm scans. This measures the helper while the panel is open. The closed bar uses a separate timer.

See [Shell memory settings](integration/RUNTIME.md#shell-memory-settings) for the service's jemalloc settings, offscreen test results and rollback steps.

## Daily tasks

Press **Super + T** or click the checklist on the bar. Type a task and press Enter. Click its box or title to mark it done. The pencil edits the recurring task or removes it after confirmation.

**More** lets you star a priority or enter a time like **9:30 AM**. Select **Remind** for a desktop notification at that minute while the shell is running. Completed tasks stay quiet.

At local midnight, or when you next log in, all tasks become unchecked. Open the calendar and click a dotted date to see that day's results. Days when the shell never ran are blank. The routine and history stay in `$XDG_STATE_HOME/minimal-shell/planner.json` (normally `~/.local/state/minimal-shell/planner.json`).

## Quick controls and calendar

**Caffeine** sits above Power profile. Turn it on to keep the screen awake and pause Hypridle’s automatic lock and display-off timers. Super+L still locks manually. The switch stays on across popup closes and monitor changes until switched off or Quickshell restarts. Each bar uses a native Wayland idle inhibitor, with no extra process or polling.

**External brightness** appears separately for connected HDMI, DisplayPort and DVI displays. Each slider reads hardware brightness when opened and sends a verified DDC/CI change on release. Laptop brightness keys still use `brightnessctl`. No background polling is required.

Install `ddcutil` for external brightness. Enable DDC/CI in the monitor menu if available. If the slider reports an error, run `python3 scripts/monitor_brightness.py HDMI-A-1` from this repository, substituting the connector shown in the panel. This reads brightness without changing it. Check that the i2c-dev module is loaded and your session can access the monitor's I²C device, then click Retry.

Audio volume/mute/output, laptop brightness, Wi-Fi/Bluetooth toggles and available power profiles. Reopen after external brightness-key changes to refresh the displayed value. **Networks... opens the native Wi-Fi popup**, not a terminal or external network manager. Saved networks appear first, with connection state, signal and security. Opening never scans. Refresh explicitly enables a bounded 15-second scan, stopped on close only if this widget started it. Saved/open networks connect directly; new WPA-PSK networks use a masked password field. Passwords are cleared from the UI after submission or close, and never logged or persisted by this shell. NetworkManager owns saved profiles and secrets. Disconnect requires a separate confirmation. Enterprise/unsupported security is left to the existing `nm-connection-editor` through Advanced setup. Native signals update the list without command polling. **Devices... now opens a native Bluetooth device popup**, not Blueman Manager. It lists saved/nearby devices with connection state and battery when reported. Use Connect/Disconnect for saved devices, Pair for new devices, and Scan nearby for a bounded 20-second discovery session. Opening alone never scans. Closing stops only discovery started by this widget; no Bluetooth commands run continuously. Native state updates use BlueZ via Quickshell.

PIN/passkey requests still use the existing Blueman authentication agent, which must remain running. Its prompt can dismiss the popup through focus handling without canceling BlueZ pairing. After approving a prompt, reopen Devices and click Connect if needed. New-device pairing and actual headset connection remain manual acceptance items. Requests have a 30-second UI timeout, with cancellation for pairing; this is not an automatic disconnection of already-connected devices. No forgetting/unpairing or auto-trust is performed. The bar does not enable Wi-Fi scanning.

Calendar is Monday-first with previous/next month and Today, with no extra timer. Power operations require a second confirmation and default focus to Cancel. The lock button explicitly uses the matching `~/.config/hypr/hyprlock.conf`. Actual logout/reboot/shutdown/lock actions were deliberately not executed during testing. Their commands are not exposed as executable power operations through IPC.

## Unified dark appearance
GTK3/GTK4 use Breeze-Dark and prefer-dark, with Papirus-Dark icons. Existing Qt5ct/Qt6ct settings have Fusion/dark palette fallbacks; the current Qt platform theme is GTK3. The modern cursor is Bibata-Modern-Ice at size 24, applied through desktop preferences, cursor defaults, user-manager/UWSM environment and Hyprland. Already-running applications may need restarting; applications with independent appearance controls can still require their own Dark setting. No new packages were installed.

Fuzzel (**Super+Space**) and Thunar (**Super+E**) share the current palette. Hyprland uses matching solid focus borders, no blur/shadows, and brief 100–150ms event-driven transitions with no bounce or looping effects. Reapply the palette through the wallpaper picker. Existing monitor layout and bindings are preserved. See `integration/APPEARANCE.md` for details and rollback.

Hyprlock has a matching clock, user and password layout without blur or animation. Fastfetch uses a compact text-only layout with accent keys and no ASCII logo. The **Minimal Slate** Qt6 login theme follows the last applied palette when login colors are installed. The theme and selection override were installed with real administrator authorization. SDDM was **not** restarted, and PAM, login sessions and autologin were not modified. The new greeter appears at the next normal login.

Details, limitations, reapplication and backup/rollback: [`integration/APPEARANCE.md`](integration/APPEARANCE.md).

## Scrolling, notifications, idle and terminal

Hyprland now uses native horizontal scrolling columns. Super+Left/Right focuses columns, and Super+F toggles fullscreen. Super+Tab returns to the previous workspace. New tiled WordCraft and PdfCraft windows open on workspace 3 and OBS on 5. Edit these rules in `~/.config/hypr/settings.lua`. Super+Alt+Left/Right moves focus between monitors. HDMI and laptop displays split workspaces 1–5 and 6–10. A single active display gets all ten.

Native themed notifications run inside this shell, with no extra notification daemon. A fullscreen window on any visible workspace silences ordinary popups across both displays. The bell shows **Auto** until you leave fullscreen or switch away from that workspace. Hidden fullscreen windows do not silence notifications. Critical alerts still appear and manual DND stays independent. Click the bell for DND, right-click to dismiss all. The stack unloads when empty. Hypridle is enabled: lock after 10 minutes, screen-off after 15, lock before sleep, no automatic suspend. Super+L and the power-menu Lock action share the same single-instance helper. Real lock/unlock passed on both displays on December 15, 2026. Sleep/resume remains untested.

Open a new Kitty with **Super+Enter** for the matching palette and native Zsh prompt. The prompt shows a short accent-colored path and adds the last exit code in rose if a command fails. Ctrl+Shift+F5 reloads Kitty colors only.

Controls, exact behavior, acceptance evidence, limitations and rollback are in [`integration/DESKTOP.md`](integration/DESKTOP.md).

## Workflow shortcuts

Print selects a screenshot region, Shift+Print captures the active window rectangle, and Super+Print captures the focused display. Review the preview, edit the filename and press Enter or Save. Escape, Cancel or closing the preview discards the capture without changing the clipboard. The saved notification has an **Open** button. Cancelling the selection stays silent. Super+H searches session-only clipboard history, Super+Shift+H clears it with confirmation, Super+N opens notification history, and Super+Shift+N toggles DND. No media controls were added. See `integration/WORKFLOW.md` for privacy limitations, dependencies and disabling clipboard capture. Shift+Delete removes one highlighted history entry. Volume and brightness indicators disappear after one second.

## Shortcut reference

**Super + /** reads labeled bindings from `~/.config/hypr/keybinds.lua` each time it opens. Keep a trailing Lua comment such as `-- Open terminal` on each single-line binding. Search by key, group or action. Numbered workspaces share one row per action. After editing bindings, run `hyprctl reload config-only`.

## Wallpaper picker
1. Press **Super+Shift+W**.
2. Select an image to preview its accent swatch and hex code. Only the selected image is sampled after you pause. Arrow keys navigate the focused list.
3. Under **Colors**, pick **Wallpaper** for black backgrounds and an accent from the image, or **Sage** for the original slate palette. Choose a fit mode and press **Apply**. Double-clicking an image applies the current options too.
4. **Undo** restores the previous image, fit and exact palette once. Keep the original file in place. Repeating the same choice preserves Undo.

Quickshell and Hyprland update immediately. Fuzzel and Hyprlock read the new colors next time they open. Kitty reloads the included palette and the native Zsh prompt uses terminal colors. Supported GTK apps and file pickers follow the active theme. After upgrading, sign out once to clear the old GTK_THEME override. Apps with independent themes may still need reopening. The optional [SDDM setup](INSTALL.md#login-colors) updates the next login screen too.

The folder icons in Papirus-Dark follow the same accent, including Home, Music and Downloads. Selecting **Sage** restores the original folder colors. On a fresh install, run `python3 integration/sage-folders.py` once. The picker updates the local SVG files when colors change and refreshes open Thunar file views. If a window still shows a cached color, press **Ctrl+R** in that folder.

ImageMagick samples a small thumbnail once per image revision. Gray wallpapers get silver. If sampling fails, the picker reports that it used Sage. The shell reads `~/.local/state/minimal-shell/palette.json` at login. You can clear `~/.cache/minimal-shell/palettes/` to force fresh samples on the next Apply.

The originals in `config/` are the color templates. If a managed file has local edits, Apply stops before overwriting it. Save those edits and reconcile the file with the snapshot before retrying.

Folder: `~/Pictures/Wallpapers`, recursively scanned only when opened or when Refresh is clicked. PNG/JPEG/WebP are supported, with up to 2,000 entries per scan. No files are downloaded, renamed, edited or deleted. Symlinks outside the wallpaper folder are rejected. Paths with spaces, apostrophes and `#` are safely passed as argument arrays and encoded file URLs.

A single preview Image uses a bounded requested image size and no persistent image cache. The names list virtualizes/reuses delegates instead of creating a thumbnail for every wallpaper. Large files can still cause temporary decoder memory peaks. The picker and preview unload on close.

Selection is applied to **all displays** and saved at `~/.local/state/minimal-shell/wallpaper.json`, including the fit mode. `minimal-wallpaper.service` becomes enabled on Apply and restores that image with the graphical session. Current selection is marked `*`. Applying verifies the backend starts; failures restore the previous saved selection where possible. The current collection contains 140 static images. You can add more to the folder and press Refresh.

## Services and commands
```sh
systemctl --user status minimal-shell.service minimal-wallpaper.service
systemctl --user restart minimal-shell.service
journalctl --user -u minimal-shell.service -b --no-pager
qs log -c minimal
qs ipc -c minimal call bar status
qs ipc -c minimal call bar popupStatus
qs ipc -c minimal call bar openPopup wallpaper
qs ipc -c minimal call bar closePopup
```
Both services are scoped to `graphical-session.target`. Bar recovery is limited to three starts per 60 seconds with a 3-second retry delay. Hyprland integration includes the Super+Shift+W wallpaper binding, the requested monitor/workspace mapping, and persistent appearance environment variables. The service files are regular files under `~/.config/systemd/user/`, with version-controlled reference copies in `integration/`. Enablement links point to those native unit files. Both services use `~/.config/quickshell/minimal` as their working directory, and the shell explicitly loads `~/.config/quickshell/minimal/shell.qml`. Hyprland uses its normal `~/.config/hypr/hyprland.lua` and adjacent Lua modules. No Downloads, scratch build tree or terminal working directory is needed at runtime. After editing a reference service, copy it into `~/.config/systemd/user/`, run `systemctl --user daemon-reload`, and restart the affected service.

For manual launching, first stop the managed service, then `qs -c minimal --no-duplicate --daemonize`. Stop that manual instance before starting the service again. QML edits auto-reload, but adding a new component can require a service restart. The service does not adopt a separately launched instance.

After a display/session environment changes, verify `systemctl --user show-environment` before restarting services. The earlier interrupted session changed Wayland socket and required a bar restart with updated environment. The next boot brought up both bars, the notification service, Hypridle, the wallpaper service and native scrolling. Physical monitor unplug/replug, suspend/resume and headset audio were subsequently reported working by the user. These are user-confirmed checks, not instrumented acceptance results.

## Tests and measured evidence

Run the isolated tests and simulated display changes first.

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
lua tests/display-layout.lua
```

The following live checks can change audio, switch workspaces and restart the bar. Review each script before running it.

```sh
python3 tests/check_live.py
python3 tests/check_popups.py
python3 tests/check_wallpaper_live.py
python3 tests/check_final.py
python3 tests/check_unified_theme.py
python3 tests/check_app_themes.py
python3 tests/check_desktop_live.py  # no lock, DPMS or suspend actions
python3 tests/check_notifications.py  # generates transient notices, requires an empty stack
python3 tests/check_scrolling.py  # temporarily focuses empty workspace 5
/usr/lib/qt6/bin/qmllint -I "$HOME/.local/opt/quickshell-0.3.2-qt6.12.1/lib/qt6/qml" *.qml
```
The Qt 6 linter exits successfully with incomplete plugin-metadata/dynamic-object warnings. `/usr/bin/qmllint` is an older tool on this machine; use the explicit Qt 6 path. Actual runtime loading and native integration tests are the acceptance checks, not a claim of warning-free lint.

- Isolated helper tests cover inventory, filenames, external/non-image rejection, state writes, failure restoration and exec of the background backend.
- Bar tests temporarily adjust/mute audio and restore it, verify current-workspace activation, compare battery/network state and span a clock update.
- Popup tests verify extra surface creation/removal, true loader destruction, brightness reads, output population, calendar navigation, and selection/cancel of each power action, plus 60 open/close cycles across all six modes.
- Wallpaper live test checks search, preview readiness, actual same-image application through QML/helper/service/swaybg, preserved image/fit selection, persistence settings, real Escape on all six popups and repeated picker destruction. It reapplies only the already saved image.
- Final service tests restart/crash only this bar to check automatic recovery. They do not restart the desktop or other apps.

`measurements/` preserves results from each milestone. CPU is percent of one logical core. RSS includes shared mappings; PSS apportions them. Some GPU allocations are excluded. Short live samples are not controlled benchmarks, maximums, or proof of long-term efficiency/leak freedom. New samples are not directly comparable with old ones if other applications/sharing changed.

## Remaining acceptance work
Screen-off and suspend/resume; full outside-click and Tab/Enter input traversal; network/Bluetooth backend loss; actual output/brightness/profile changes and disruptive power actions. Test when safe for your current work. Rebuild the local runtime after Qt updates.

## Rollback
```sh
# Stop this rice and its background without touching data or Git history.
systemctl --user disable --now minimal-shell.service minimal-wallpaper.service
# Re-enable after choosing to use it again.
systemctl --user enable --now minimal-shell.service minimal-wallpaper.service
```
For per-file rollback after a snapshot restore, see [Recovery](INSTALL.md). Runtime rollback is documented in [RUNTIME.md](integration/RUNTIME.md).

Git milestones: `50e74b2` static foundation, `7ad37d5` essential widgets, `e6adca3` initial popups, `73caddd` managed startup, `1204456` Qt-matching runtime.

## Measured samples
The latest six-popup stress regression (60 open/close cycles, then 30 seconds with popups closed) observed shell CPU at 0.300% of one core, 202.2 MiB PSS / 355.3 MiB RSS. Result: `measurements/popups.json`. This includes retained Qt/preview/GPU-side caches after stress, not a cold-start footprint, and does not prove a memory plateau.

At the earlier wallpaper milestone, after popup tests and 65 seconds on 2 displays: shell 0.246% of one core, 155.6 MiB PSS / 286.6 MiB RSS. Static background: 0.000% of one core, 4.2 MiB PSS / 15.3 MiB RSS. Combined at that earlier milestone: 159.8 MiB PSS / 301.9 MiB RSS. These are short live observations, not guarantees or directly controlled before/after comparisons. Earlier results: `measurements/polished.json`.
