# Desktop polish implementation plan

Use native execution with one final review. Test in an isolated checkout before updating the working desktop.

1. [x] Test saved, cancelled, failed and clipboard-only failures in tests/test_screenshot.py. Wire the Print bindings to bounded actionable notifications in scripts/screenshot.py. Open only the newly saved file.
2. [x] Test changes and no-op applies. Update scripts/wallpaper.py, scripts/palette.py and the GTK and terminal settings. Verify the Kitty reload and GTK palette change with running test clients. Preserve local edits and avoid closing windows.
3. [x] Build scripts/install.py on scripts/restore.py. Preview by default, list required and optional packages, handle the local or Arch Quickshell runtime, allow portable monitor defaults, install user services and themes, and provide recovery instructions. Test on a temporary home, including reruns and conflicts. Never run a fresh installation against this desktop.
4. [x] Update INSTALL.md and README.md. Verify the full test suite, live config and app integrations, review changes and leave them uncommitted.

Review focus includes command argument safety, notification timeouts, avoiding redundant theme work, backup coverage and missing dependencies.
