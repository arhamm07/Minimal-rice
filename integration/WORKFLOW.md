# Workflow shortcuts

No media controls were added. Existing Super+V floating and Super+W wallpaper bindings stay unchanged.

| Shortcut | Action |
| --- | --- |
| Print | Select screenshot region (Escape cancels) |
| Shift+Print | Capture active window rectangle |
| Super+Print | Capture focused display |
| Super+H | Search text clipboard history with Fuzzel |
| Super+Shift+H | Clear clipboard history after confirmation |
| Super+N | Toggle notification history (Escape closes) |
| Super+Shift+N | Toggle Do Not Disturb |

Screenshots use grim/slurp on demand, save PNGs under `~/Pictures/Screenshots` and copy the result with wl-copy. A copy failure retains the saved image. Window capture is a rectangular screen capture, not an isolated or occlusion-free window render. No screenshot daemon runs.

Clipboard history uses wl-paste/cliphist and one enabled `minimal-clipboard.service`. It records only bounded UTF-8 text: 100 entries, 64 KiB per entry, with a 16 MiB database ceiling. Storage is session-only under `$XDG_RUNTIME_DIR/minimal-clipboard`, directory mode 0700 and database mode 0600. Stopping the service removes its history. Clearing history does not change the current clipboard. The first watch callback is dropped to avoid reading the preexisting clipboard (if no startup callback arrives, the first new copy is skipped instead).

**Password exclusions are best-effort, not a security guarantee.** Sensitive hints, known password-manager focused classes and unavailable metadata are rejected. Hints are optional and focus can race. Browser password fields, extensions and unmarked secrets can still be captured. Runtime memory can be swapped and same-user processes can access it. Disable before handling secrets:

```sh
systemctl --user disable --now minimal-clipboard.service
# Enable again when desired:
systemctl --user enable --now minimal-clipboard.service
```

Notification history keeps the last 100 non-transient notices in memory only, including notices suppressed by DND. Text lengths are bounded. History has no stored executable actions and clears on shell restart. Use the panel's confirmed Clear history button. Critical notices still bypass DND.

Installed shortcuts are in `~/.config/hypr/minimal-workflow.lua`, loaded from `hyprland.lua`. Repository `config/` contains matching installed snapshots. To restore the clipboard service, copy its unit into `~/.config/systemd/user`, daemon-reload and enable it. Dependencies are grim, slurp, wl-clipboard, cliphist, fuzzel, Python and the existing Quickshell runtime.

Validation: 53 unit/integration tests passed, including real cliphist with an isolated synthetic database and mocked screenshot/clipboard operations. A real synthetic notification survived toast expiry and its history panel opened/closed correctly without reading or clearing personal history. The clipboard watcher starts with the expected private permissions; personal clipboard contents were not inspected. Screenshot pointer selection and real clipboard picker selection remain manual acceptance checks. Existing history was preserved instead of rerunning the destructive empty-history stress precondition.
