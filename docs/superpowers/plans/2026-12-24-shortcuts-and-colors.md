# Shortcut reference, accent preview, Undo and SDDM

Use native execution with one independent final review. Build against an isolated copy of the working tree, preserving the pending desktop improvements. Reuse the existing Quickshell panel and Python helpers.

- [x] Test shortcut discovery against config/hypr/keybinds.lua, including number keys. Add Super + / and a searchable, on-demand panel in shell.qml and PopupPanel.qml. Check keyboard focus, filtering and dismissal.
- [x] Test preview, failed application, repeat application, missing files and exact restoration. Extend scripts/wallpaper.py and WallpaperPicker.qml. Reuse cached extraction, discard stale results, keep a single recovery choice, and update the picker after Undo.
- [x] Test the SDDM theme with valid and missing colors in greeter test mode. Have Apply and Undo update only a dedicated palette file. Keep QML and the containing directory administrator-owned. Back up the installed theme before an authorized update. Leave SDDM running.
- [x] Update usage and recovery instructions. Run Python tests, validate Lua and exercise Quickshell. Review changes for input safety, preservation of existing edits and zero additional idle processes. Leave changes uncommitted.
