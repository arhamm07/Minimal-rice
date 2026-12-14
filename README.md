# Minimal Quickshell

Chunks 1 through 4: essential bar, on-demand controls, calendar, safe power menu, and session-scoped managed startup. The Qt compatibility warning remains a known limitation.

## Design
- One process with a 28 logical-pixel top bar per connected display.
- Opaque `#17191c` background, `#c7ccd1` text, existing Noto Sans Mono font.
- No animations, blur, shadows, images, visualizers, or background shell-command loops.
- One shared native minute-precision SystemClock, PipeWire output tracker, UPower battery service, and Networking service. Hyprland state comes from its native IPC integration.
- Wi-Fi scanning is not enabled by this bar. Network label indicates link type, not a guarantee of internet connectivity. Full connectivity state is available through diagnostics.
- Native service subscriptions update labels on change. One root-owned LazyLoader instantiates a single popup and destroys it when closed. Only the selected popup content exists. Qt module/GPU caches may retain allocations even after content destruction.

## Widgets
- Left: existing ordinary workspaces on each monitor, sorted numerically. Active workspace highlighted. Click to activate. Special workspaces are not listed. Long names are truncated.
- Center: day and time, minute precision, no seconds.
- Right: Wi-Fi/LAN/offline status, volume/mute, battery percentage. `AC` means plugged in, including pending-charge states. Low battery is highlighted at 15% or less.
- Click volume to mute/unmute. Scroll over volume for 5 percentage-point steps, capped at 100%.
- Battery is hidden when absent. Unavailable audio/network services display `VOL --`/`NET --` instead of crashing.
- Click network status for quick controls, clock for calendar, or `PWR` for the session menu. Click the same trigger to toggle. Escape, Close, or an outside click dismisses the popup. Tab navigates controls; Enter/Space activates buttons.
- Controls include audio volume/mute/output, laptop brightness, Wi-Fi and Bluetooth toggles, and available power profiles. Brightness is read once when opening and after writes, never polled. External brightness-key changes are reflected on reopening.
- Networks opens existing `kitty -e nmtui connect` for saved and new Wi-Fi networks. Devices opens existing Blueman for Bluetooth pairing. Native toggles change connectivity only when explicitly clicked. The bar never enables Wi-Fi scanning itself.
- Calendar has Monday-first month view, previous/next month, and Today. Date is captured when opened, with no additional timer.
- Power menu offers stock-config Hyprlock and two-step Logout/Reboot/Shutdown. Confirmation defaults focus to Cancel. Closing/canceling never executes an action. Power commands are not exposed through IPC. Save work before using them.
- No notification daemon, media widget, weather, or extra packages were added.

## Commands and startup
The enabled user service is `minimal-shell.service`. It starts with the graphical session, stops with it, and restarts after failures after a 3-second delay, limited to three starts per 60 seconds. It requires Wayland and Hyprland session environment variables. It runs Quickshell directly, with no resident wrapper process. The unit is tracked in `integration/` and linked into `~/.config/systemd/user/`. Hyprland's Lua configuration remains untouched.

```sh
systemctl --user status minimal-shell.service
systemctl --user restart minimal-shell.service
systemctl --user stop minimal-shell.service
systemctl --user start minimal-shell.service
journalctl --user -u minimal-shell.service -b --no-pager
qs list --all
qs log -c minimal
qs ipc -c minimal call bar status
qs ipc -c minimal call bar popupStatus
qs ipc -c minimal call bar openPopup controls
qs ipc -c minimal call bar closePopup
```
For a manual test only, first stop the service, then use `qs -c minimal --no-duplicate --daemonize`. Stop the manual instance before starting the service again. The service does not adopt an independently launched instance.

QML edits auto-reload. After adding new component files, restart the service if the QML engine has not discovered them. No new Hyprland keyboard shortcuts were added. Existing Super+Q/R/E bindings remain unchanged. Popup screen removal is handled through the native screen-model signal, not polling. The actual physical-monitor unplug path was not tested.

## Rollback
Disable autostart and stop this shell with `systemctl --user disable --now minimal-shell.service`. This leaves all configuration and Git history intact, with no effect on other applications. Existing Hyprland config is unchanged and backed up at `~/quickshell-foundation-backup-2026-12-14/hypr/`. Re-enable with `systemctl --user enable --now minimal-shell.service`.

To recreate the user service link on this same machine, link `integration/minimal-shell.service` into `~/.config/systemd/user/`, run `systemctl --user daemon-reload`, then enable it. The provided service depends on this configuration being named `minimal`.

The Git repository contains each completed chunk. The static chunk-1 foundation is commit `50e74b2`. To inspect it without changing the live configuration: `git show 50e74b2:shell.qml`.

## Testing
```sh
/usr/lib/qt6/bin/qmllint -I /usr/lib/qt6/qml shell.qml Bar.qml
python3 tests/check_live.py
python3 tests/check_popups.py
python3 tests/check_final.py
```
Use the explicit Qt 6 linter path: `/usr/bin/qmllint` on this machine is older and cannot parse these Qt 6 files. The Qt 6 linter still reports incomplete Quickshell type-metadata warnings (Hyprland reexports, opaque models, and platform-selected PanelWindow). Actual runtime loading and integration tests are the acceptance checks, not a claim of warning-free static lint.

The live test temporarily mutes/adjusts audio and restores its original state. It is tailored to this laptop's current Wi-Fi connection. It checks the native action functions shared by the mouse controls, not automated pointer input. It samples for 65 seconds to span a clock update. Do not edit QML or run other shell benchmarks during that sample.

Popup checks verify actual compositor surface creation/removal, LazyLoader destruction, output-list population, brightness reads, calendar navigation, and power selection/cancel. They repeat 30 open/close cycles and record post-close resource readings. Tests never confirm power actions, lock the desktop, disconnect Wi-Fi/Bluetooth, or change brightness/profile/output. Pointer input and complete keyboard traversal still require manual acceptance testing. Escape is covered by the final acceptance test. Native action functions, focus handling code, and visual layout were checked, but this is not a claim of fully automated end-to-end input coverage.

Final acceptance restarts only the bar, deliberately kills only its service main process once to verify bounded automatic recovery, sends real Escape key events through the installed Hyprland dispatcher to all three popup types, checks QML hot reload and the unchanged Hyprland configuration, then samples 120 seconds without popup activity. It does not restart your desktop session or other applications. Escape dismissal is verified; outside-click and full Tab/Enter traversal remain manual acceptance items.

`measurements/` contains historical foundation readings and current widget readings. CPU is percent of one logical core. RSS includes shared mappings; PSS apportions them. Some GPU memory is not represented. Short live samples cannot establish long-term idle usage or leak freedom.

Verified display geometry: eDP-1 at scale 1.5, HDMI-A-1 at scale 1. Visual bar-only screenshot inspected for alignment. No disruptive network disconnects, battery removal, suspend, or backend audio/network service restarts were performed. The Quickshell service alone was restarted and crash-tested.

## Environment warning
Quickshell 0.3.2 reports it was built against Qt 6.12.0 while installed Qt is 6.12.1. The local installed and repository-database package versions are both `0.3.2-1`; reinstalling that identical build does not resolve the mismatch. No database refresh, partial Qt downgrade, full system upgrade, or toolchain installation was performed. An official package recipe fetch was blocked by upstream anti-bot protection. Runtime tests pass, but that is not proof of binary compatibility or production stability. A Quickshell package rebuilt against the installed Qt remains necessary to remove the warning. This was investigated, not fixed. No packages were changed by this rice implementation.

## Remaining acceptance work
- Resolve the documented binary Qt build/runtime mismatch with a matching package build.
- Exercise login startup, suspend/resume, actual monitor hotplug and service loss when convenient, without risking unsaved work.
- Manually verify outside-click dismissal, complete keyboard traversal, audio-output switching, brightness/profile writes and wireless managers.
- Real logout/reboot/shutdown/lock were deliberately not executed by the tests. Longer idle/battery measurements are still needed before making strong efficiency/stability claims.

## Recorded chunk-2 sample
Two displays, 65 seconds with one minute-clock update: 0.277% of one logical core, 139.9 MiB PSS, 248.3 MiB RSS. Native action/state checks passed. This is a live short-duration sample, not a maximum or long-term idle guarantee.

## Recorded chunk-3 sample
After all popup types had been opened and 30 extra open/close cycles: 0.200% of one logical core over 30 seconds with popups closed, 153.5 MiB PSS, 262.0 MiB RSS. Warm PSS was 155.4 MiB and immediately after cycling 154.6 MiB. No monotonic growth was established in this short test, but it does not prove leak freedom. Loader content and popup surfaces were absent after closing.

## Final acceptance result
The managed bar passed duplicate-launch, restart, one controlled crash recovery, real Escape dismissal on all three popups, and hot-reload checks. It remained the same process throughout a 120-second closed-popup sample: 0.225% of one logical core, 125.1 MiB PSS, 254.1 MiB RSS. The live desktop was not a controlled benchmark. PSS varies with sharing, so differences from earlier samples do not establish an optimization. Full details: `measurements/final.json`.

After the interrupted server reload the Wayland display changed from wayland-1 to wayland-2 while the old shell still ran. Restarting `minimal-shell.service` reconnected it using the updated user-manager environment. For future display/session recovery, check `systemctl --user show-environment` before restarting this service. Actual fresh-login startup remains to be verified.
