# Ridgeline implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal** Match both screens to the chosen Ridgeline artwork and the current wallpaper accent.

**Architecture** Use a fixed mountain mask and the existing palette. Cache the lock image on theme changes. SDDM can tint the same design using its existing accent token and a static mask installed with the theme.

**Tech Stack** Hyprlock, Qt Quick, Python and ImageMagick.

**Spec** [Approved Ridgeline design](../specs/2027-01-02-ridgeline.md)

## Global constraints

No additional services, wallpaper reads at login, changes to authentication or automatic logout. Keep all existing controls and use the current 12-hour clock. Preserve both generated and customized configurations.

## 1. Artwork and lock

- [x] In tests/test_palette.py and tests/test_app_themes.py check two accent colors, Sage, undo and exact prior clock templates. Replace the obsolete dot assertion with checks for a dot-free clock. Run these tests before editing the templates.
- [x] Use the selected Ridgeline wallpaper to prepare the fixed artwork. Integrate the cached lock image with scripts/palette.py and config/hypr/hyprlock.conf. Preserve existing lock behavior and fallback if the artwork is unavailable.
- [x] Verify that applying the same palette avoids regenerating art, and user edits remain protected.

## 2. Login

- [x] Update integration/sddm-minimal-slate/Main.qml with the matching static artwork and centered date and time. Retain authentication, failure text and session selection. Use the existing theme.conf.user accent.
- [x] Render isolated previews for both monitor sizes. Check that controls stay visible, including in the fallback theme.
- [x] Back up existing files and install the greeter assets with administrator authentication. Do not restart SDDM. Update the live lock theme with the current palette.

## 3. Verification

- [x] Run python3 -m unittest discover -s tests and git diff --check. Verify theme switching in a temporary home, inspect installed files and compare against the previews. Leave the live session and GitHub untouched.

## Review focus

Preserve lock access, contrast, fallback, custom file protection and no new background services. Report any untested real authentication steps.
