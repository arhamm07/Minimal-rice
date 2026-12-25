# Portable desktop implementation plan

> **For agentic workers:** Use superpowers:executing-plans or superpowers:subagent-driven-development. Track progress below.

**Goal** — Make Minimal Slate easy to evaluate, install and undo on a second Arch machine.

**Architecture** — Thin Bash entry points call the existing Python modules. Keep one package catalogue, a per-user installation record and portable config templates. Use local measurements and screenshots of the actual Quickshell components.

**Stack** — Arch Linux, pacman, Python, Bash, systemd user services, GSettings, Hyprland Lua, Quickshell.

**Spec** — [Approved design](../specs/2026-12-25-portable-desktop-design.md)

## Global constraints

Keep the running desktop, installed packages and local hardware settings untouched. Test mutations in temporary homes with simulated package and service operations. No automatic system upgrades, login changes, hardware setup, pushes or commits.

## Review focus

Check fresh and repeated runs, conflicting files, wallpaper-generated edits, pre-existing packages and services, and screenshots for private information.

## Tasks

- [x] **Portable setup.** Extend tests/test_install.py for a lean default, app flags, invalid names and portable output. Confirm failures. Add install.sh and update scripts/install.py, config/hypr and integration/snapshot-files.txt. Remove the dock option and personal display settings from installable templates. Keep optional shortcuts paired with selected apps. Verify previews and install in a temporary home.
- [x] **Recovery.** Add tests for uninstall.sh with previous files, preferences, services, packages, later user edits and palette changes. Verify failures before implementing. Use scripts/restore.py and an installation record to undo owned changes, protect unrelated data and limit explicit removal to tracked packages. Exercise a full round trip and an interrupted operation.
- [x] **Gallery.** Capture the split bar, control center, device panels, battery, audio, calendar, planner, usage, shortcuts, wallpaper picker, notifications and session actions where available. Use isolated sample data for private surfaces. Inspect each preview for readability and privacy.
- [x] **Reader guide.** Rewrite README.md and INSTALL.md with the gallery, supported environment, copyable commands, app tables, shortcuts, performance context and uninstall instructions. Verify links, flags, shell syntax, Python tests and repository diff. Review the full result before handoff.
