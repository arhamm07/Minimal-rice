# Ember desktop polish implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal** Carry Ember through notifications, level feedback, workspaces, apps and login. Publish an accurate local gallery and performance comparison.

**Architecture** Share visual components across existing QML surfaces. Edit the palette sources and apply only their relevant live outputs. Keep SDDM separate from the portable installer.

**Tech Stack** Quickshell, Qt Quick, GTK 3, Fuzzel, SDDM, Python

**Spec** [Ember polish](../specs/2027-01-01-ember-polish.md)

## Global constraints

Keep JetBrainsMono Nerd Font, wallpaper accents, keyboard behavior, device settings and authentication unchanged. No new daemons, clipboard capture, public upload or session restart.

## 1. Shell

- [x] Record a 65-second shell sample. Extend tests/ember.sh and tests/bar-layout.sh. Check empty, occupied and active presentation and level endpoints with assertions such as `if (level.filledTicks !== 0) throw Error("Minimum")`. Confirm missing behavior first.
- [x] Share the mountain header between PopupPanel.qml and NotificationHistory.qml. Retain clear confirmation, DND and keyboard dismissal. In Notifications.qml synchronize the timeout cue with replacements and hide it for critical or persistent notices.
- [x] Reuse segmented styling in LevelIndicator.qml. Show occupancy in Bar.qml from existing Hyprland data. Retain shortcuts, active circle, click areas and classic layout.
- [x] Run `bash tests/ember.sh && bash tests/bar-layout.sh && bash tests/audio-controls.sh`. Require exit zero and verify live popups without clearing user history.

## 2. Applications and login

- [x] Check theme generation with tests/test_app_themes.py and tests/test_palette.py. Add coverage for dynamic and Sage output, especially selected text and the greeter clock.
- [x] Refine config/fuzzel/fuzzel.ini and Thunar-specific rules in config/gtk-3.0/gtk.css. Apply through existing palette paths, preserving user overrides, icon view and file chooser contrast.
- [x] Style integration/sddm-minimal-slate/Main.qml and test in an isolated preview. Back up and install only the reviewed greeter styling with administrator authorization if available. Never restart SDDM.
- [x] Run theme tests and verify generated configs and visible selections.

## 3. Gallery and measurements

- [x] Render affected docs/screenshots images using safe demonstration data. Inspect images for clipping, private information and accurate current controls. Update README.md.
- [x] Record measurements with 65 seconds of process CPU ticks and PSS/RSS from smaps_rollup. Report the original published baseline separately from the current before/after samples.
- [x] Run `python3 tests/check_popups.py --quick` and `git diff --check`. Require successful exits. Review all changes. Leave git publication to a separate request.

## Review focus

Check replacement and persistent notifications, muted and zero levels, two-digit workspaces, dark selected text and login fallback. Verify image links and describe any untested privileged step.
