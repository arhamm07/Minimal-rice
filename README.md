# Minimal Quickshell

Chunks 1 and 2: opaque foundation and essential widgets. No permanent startup changes.

## Design
- One process with a 28 logical-pixel top bar per connected display.
- Opaque `#17191c` background, `#c7ccd1` text, existing Noto Sans Mono font.
- No animations, blur, shadows, images, visualizers, or background shell-command loops.
- One shared native minute-precision SystemClock, PipeWire output tracker, UPower battery service, and Networking service. Hyprland state comes from its native IPC integration.
- Wi-Fi scanning is not enabled by this bar. Network label indicates link type, not a guarantee of internet connectivity. Full connectivity state is available through diagnostics.
- Native service subscriptions update labels on change. Future popups will be loaded only on demand and unloaded when closed. None exist yet.

## Widgets
- Left: existing ordinary workspaces on each monitor, sorted numerically. Active workspace highlighted. Click to activate. Special workspaces are not listed. Long names are truncated.
- Center: day and time, minute precision, no seconds.
- Right: Wi-Fi/LAN/offline status, volume/mute, battery percentage. `AC` means plugged in, including pending-charge states. Low battery is highlighted at 15% or less.
- Click volume to mute/unmute. Scroll over volume for 5 percentage-point steps, capped at 100%.
- Battery is hidden when absent. Unavailable audio/network services display `VOL --`/`NET --` instead of crashing.
- No output picker, Wi-Fi connection popup, notification daemon, or control center in this chunk.

## Commands
```sh
qs -c minimal --no-duplicate --daemonize
qs list --all
qs log -c minimal
qs ipc -c minimal call bar status
qs kill -c minimal
```
QML edits auto-reload. After adding new component files, restart the configuration if the QML engine has not discovered them. No Hyprland autostart entry or keyboard shortcuts were added. Existing Super+Q/R/E bindings remain unchanged.

## Rollback
Stop with `qs kill -c minimal`. Existing Hyprland config is unchanged and backed up at `~/quickshell-foundation-backup-2026-12-14/hypr/`.

The Git repository contains each completed chunk. The static chunk-1 foundation is commit `50e74b2`. To inspect it without changing the live configuration: `git show 50e74b2:shell.qml`.

## Testing
```sh
/usr/lib/qt6/bin/qmllint -I /usr/lib/qt6/qml shell.qml Bar.qml
python3 tests/check_live.py
```
Use the explicit Qt 6 linter path: `/usr/bin/qmllint` on this machine is older and cannot parse these Qt 6 files. The Qt 6 linter still reports incomplete Quickshell type-metadata warnings (Hyprland reexports, opaque models, and platform-selected PanelWindow). Actual runtime loading and integration tests are the acceptance checks, not a claim of warning-free static lint.

The live test temporarily mutes/adjusts audio and restores its original state. It is tailored to this laptop's current Wi-Fi connection. It checks the native action functions shared by the mouse controls, not automated pointer input. It samples for 65 seconds to span a clock update. Do not edit QML or run other shell benchmarks during that sample.

`measurements/` contains historical foundation readings and current widget readings. CPU is percent of one logical core. RSS includes shared mappings; PSS apportions them. Some GPU memory is not represented. Short live samples cannot establish long-term idle usage or leak freedom.

Verified display geometry: eDP-1 at scale 1.5, HDMI-A-1 at scale 1. Visual bar-only screenshot inspected for alignment. No disruptive network disconnects, battery removal, suspend, or service restarts were performed. Those cases still need broader testing.

## Environment warning
Quickshell 0.3.2 reports it was built against Qt 6.12.0 while installed Qt is 6.12.1. It currently loads, but warns about potential crashes. A matching package rebuild/update remains recommended before production use. No package changes were made here.

## Next chunks, not implemented
3. Lazy-loaded quick controls, calendar, safe power menu.
4. Broader performance/stability checks and permanent startup integration.

## Recorded chunk-2 sample
Two displays, 65 seconds with one minute-clock update: 0.277% of one logical core, 139.9 MiB PSS, 248.3 MiB RSS. Native action/state checks passed. This is a live short-duration sample, not a maximum or long-term idle guarantee.
