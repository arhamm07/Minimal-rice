# Bar controls implementation plan

> **For agentic workers:** Use superpowers:executing-plans or superpowers:subagent-driven-development. Track steps below.

**Goal** — Open the full controls from the active workspace and individual settings from the status icons.

**Architecture** — Keep the single Quickshell popup loader. Track whether a device page belongs to the centered controls so its position and dismissal follow how it opened.

**Stack** — QML, Hyprland, PipeWire, Bluetooth and UPower.

**Spec** — [Bar controls](../specs/2026-12-25-bar-controls-design.md)

## Global constraints

Preserve split layout, theme, shortcuts, Escape and outside-click dismissal. Load pages on demand. Add no daemons or polling. Leave changes uncommitted.

## Review focus

Check other workspaces still switch, placement follows the clicked monitor, device navigation keeps its position, missing readings stay hidden and the bar fits with ten workspaces.

## Task 1 — One popup and device navigation

- [x] Extend tests/check_popups.py to distinguish direct device pages from centered controls navigation. Check one visible popup, stable position on Back and close on dismissal. Confirm the current layout fails.
- [x] In shell.qml and PopupPanel.qml keep openPopup(mode, targetScreen) for direct access. Add openDevicePage(mode) for transitions from QuickControls.qml. Retain the centered panel height on nested pages only.
- [x] In Bar.qml route the active workspace to controls and preserve activateWorkspace(id) for the rest. Route network and Bluetooth to standalone pages. In WifiView.qml and BluetoothView.qml show Close for direct entry and Back for nested entry.
- [x] Verify switching workspaces, placement on the clicked monitor and dismissal with the popup checks.

## Task 2 — Volume and battery

- [x] Add volume and battery cases to tests/check_popups.py and missing-device fixtures to tests/bar-layout.sh. Verify failure before adding modes.
- [x] Register volume and battery in shell.qml and PopupPanel.qml. Share slider and mute between QuickControls.qml and the volume page through VolumeControls.qml. In Bar.qml preserve wheel adjustment and move mute to right-click.
- [x] Add BatteryView.qml using existing services.battery and available physical battery readings. Show charge, status, time, watts and health when valid. Hide the button if absent.
- [x] Run bash tests/bar-layout.sh with ten workspaces, check unavailable readings and audio, run popup checks and python3 -B -m unittest discover -s tests. Review git diff --check and Quickshell logs.
