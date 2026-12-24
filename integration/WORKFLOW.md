# Workflow shortcuts

Volume and brightness changes show a one-second indicator on the focused screen. The existing audio service and brightness commands supply the values without polling.

| Shortcut | Action |
| --- | --- |
| Super+Enter / Super+E | Open Kitty / Thunar |
| Super+Q / Super+V / Super+F | Close window / toggle floating / toggle fullscreen |
| Super+W / Super+P | Open WordCraft / PdfCraft |
| Super+B / Super+C | Open Helium / Wu |
| Super+O / Super+Z | Open OBS / Zoom |
| Super+Shift+W | Open the wallpaper picker |
| Super+Shift+P | Toggle pseudo-tiling on supported layouts |
| Super+1–0 / Super+Shift+1–0 | Focus a workspace / move the window there |
| Super+S / Super+Shift+S | Toggle scratchpad / send window to scratchpad |
| Super+L | Lock the session |
| Super+Alt+Left / Right | Focus the monitor to the left / right |
| Super+Alt+Shift+Left / Right | Move the focused window to the left / right monitor |
| Super+Left / Right | Focus the adjacent column |
| Print | Select screenshot region (Escape cancels) |
| Shift+Print | Capture active window rectangle |
| Super+Print | Capture focused display |
| Super+M | Log out immediately using UWSM. The power menu asks for confirmation. |
| Super+Space | Open the application launcher |
| Super+H | Search text clipboard history with Fuzzel |
| Shift+Delete inside Super+H | Remove only the highlighted entry and close the picker. The current clipboard stays unchanged. |
| Super+Shift+H | Clear clipboard history after confirmation |
| Super+N | Toggle notification history (Escape closes) |
| Super+Shift+N | Toggle Do Not Disturb |

Super+Space, Super+H and Super+Shift+H share one per-display launcher lock. While one of these pickers is open, another shortcut leaves it in place. Press Escape to close it before switching. The lock is released on exit, even if the launched application stays open.

Screenshots use grim/slurp on demand, preview the image in GTK before saving PNGs under `~/Pictures/Screenshots` and copying the result with wl-copy. Press Enter to save or Escape to discard. Existing files are never overwritten. A copy failure retains the saved image. Window capture is a rectangular screen capture, not an isolated or occlusion-free window render. No screenshot daemon runs.

Clipboard history uses wl-paste/cliphist and one enabled `minimal-clipboard.service`. It records only bounded UTF-8 text: 100 entries, 64 KiB per entry, with a 16 MiB database ceiling. Storage is session-only under `$XDG_RUNTIME_DIR/minimal-clipboard`, directory mode 0700 and database mode 0600. Stopping the service removes its history. Clearing history does not change the current clipboard. The first watch callback is dropped to avoid reading the preexisting clipboard (if no startup callback arrives, the first new copy is skipped instead).

**Password exclusions are best-effort, not a security guarantee.** Sensitive hints, known password-manager focused classes and unavailable metadata are rejected. Hints are optional and focus can race. Browser password fields, extensions and unmarked secrets can still be captured. Runtime memory can be swapped and same-user processes can access it. Disable before handling secrets:

```sh
systemctl --user disable --now minimal-clipboard.service
# Enable again when desired:
systemctl --user enable --now minimal-clipboard.service
```

Notification history keeps the last 100 non-transient notices in memory only, including notices suppressed by DND. Text lengths are bounded. History has no stored executable actions and clears on shell restart. Use the panel's confirmed Clear history button. Critical notices still bypass DND.

Edit shortcuts in `~/.config/hypr/keybinds.lua`. Run `hyprctl reload config-only` after saving a module, then `hyprctl configerrors` to check it. Repository `config/` contains matching installed snapshots. To restore the clipboard service, copy its unit into `~/.config/systemd/user`, daemon-reload and enable it. Dependencies are grim, slurp, wl-clipboard, cliphist, fuzzel, Python, python-gobject, gtk3 and the existing Quickshell runtime.

Validation: 53 unit/integration tests passed, including real cliphist with an isolated synthetic database and mocked screenshot/clipboard operations. A real synthetic notification survived toast expiry and its history panel opened/closed correctly without reading or clearing personal history. The clipboard watcher starts with the expected private permissions; personal clipboard contents were not inspected. Screenshot pointer selection and real clipboard picker selection remain manual acceptance checks. Existing history was preserved instead of rerunning the destructive empty-history stress precondition.

## HDMI and laptop workspaces

With HDMI-A-1 and eDP-1 active, workspaces 1–5 belong to HDMI and 6–10 to the laptop. With just one active, all ten belong to it. Super+0 opens workspace 10. After a connector change, Hyprland waits 350 ms for events to settle before checking workspace assignments. It moves whole numbered workspaces and leaves scratchpads alone. Only startup explicitly focuses HDMI.

Display rules live in `~/.config/hypr/monitors.lua`. The simulation uses the same module from `config/hypr/`. Run `lua tests/display-layout.lua` from the repository root to test simulated changes.
