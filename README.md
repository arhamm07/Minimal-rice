# Minimal Quickshell

Chunk 1: static foundation only. No widgets or permanent startup changes yet.

## Design
- One process, one 28 logical-pixel top bar per connected display.
- Opaque `#17191c` background, `#c7ccd1` text, existing Noto Sans Mono font.
- No animations, blur, shadows, images, service subscriptions, timers, or subprocesses.
- Uses screen model changes for display hotplug, with native per-display scaling.
- Future widgets will use shared service objects. Future popups will be created on demand and unloaded when closed. None are instantiated in this foundation.

## Commands
```sh
# Start without duplicates
qs -c minimal --no-duplicate --daemonize

# Inspect
qs list --all
qs log -c minimal

# Stop only this configuration
qs kill -c minimal
```
Quickshell watches QML files and reloads changes automatically. Startup is deliberately not added to Hyprland in this chunk. There are no new keyboard shortcuts yet. Existing Super+Q, Super+R, and Super+E remain unchanged.

## Rollback
Stop with `qs kill -c minimal`. Nothing else is needed to restore the previous session appearance. Hyprland configuration was copied to `~/quickshell-foundation-backup-2026-12-14/hypr/` before work. Existing Hyprland settings were not edited.

## Checks and profiling
- Actual compositor layer geometry verified on eDP-1 (1280 logical pixels wide, scale 1.5) and HDMI-A-1 (1920 logical pixels wide, scale 1).
- Baseline and post-start readings are saved in `measurements/`.
- Baseline is a 10-second whole-system live sample, not a controlled idle measurement.
- Foundation measurement samples the shell over 20 seconds after startup. CPU is percentage of one logical core. RSS includes shared mappings. PSS apportions shared mappings, and neither fully accounts for GPU allocations.
- A short sample cannot establish long-term idle usage, stability, or leak freedom. Those will be tested again as functionality is added.

## Environment warning
Installed Quickshell 0.3.2 reports it was built against Qt 6.12.0 while installed Qt is 6.12.1. It currently loads successfully, but the package warns of potential crashes. A matching rebuild/package update is recommended before treating the shell as production-ready. No package changes were made for this foundation.

## Next chunks, not implemented
2. Workspaces, minute clock, battery, volume, network.
3. Lazy controls, calendar, safe power menu.
4. Broader performance/stability checks and permanent startup integration.

## Recorded foundation result
20-second sample on two displays: 0.0% of one core at timer resolution, 130.9 MiB PSS, 236.1 MiB RSS. This is a short observation, not a zero-CPU guarantee. Duplicate-launch, stop/restart, compositor reservation, and unchanged Hyprland config checks passed.
