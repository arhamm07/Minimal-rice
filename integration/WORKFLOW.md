# Workflow shortcuts

Volume and brightness changes show a one-second indicator on the focused screen. The existing audio service and brightness commands supply the values without polling.

| Shortcut | Action |
| --- | --- |
| Super+Enter / Super+E | Open Foot / Thunar |
| Super+Q / Super+V / Super+F | Close window / toggle floating / toggle fullscreen |
| Super+O | Open Kooha with the optional recorder installed |
| Alt+Tab / Alt+Shift+Tab | Cycle windows forward / backward. Release Alt to focus, or press Escape to cancel. |
| Super+D | Search windows by title, app or workspace. Use arrows and Enter to focus one. |
| Super+Tab | Switch to the previous workspace |
| Super+/ | Search shortcuts or choose a category |
| Super+Shift+W | Preview with Up and Down, then choose Apply. Undo restores the previous wallpaper and colors. |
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
| Super+H | Search Quickshell history, including image previews. Enter copies the selection. |
| Shift+Delete inside Super+H | Remove only the highlighted entry. The current clipboard stays unchanged. |
| Super+Shift+H | Clear clipboard history after confirmation |
| Super+N | Toggle notification history (Escape closes) |
| Super+Shift+N | Toggle Do Not Disturb |

Click the volume icon to choose an output, change the default microphone gain or mute individual playback streams. An app can have more than one stream. The extra controls load when you open the panel.

After a capture, choose Crop, Annotate, Highlight or Redact and drag on the preview. Redact covers the area in opaque black. Undo reverses the last edit. Enter saves the final PNG in `~/Pictures/Screenshots` and copies it to the clipboard. Escape discards the capture. Window capture includes anything visible over that window.

The optional Quickshell clipboard panel uses the existing `wl-paste` watcher and `cliphist`. It keeps up to 100 items, accepts UTF-8 text up to 64 KiB and PNG or JPEG images up to 2 MiB each, and clears the database if it exceeds 16 MiB. Storage is session-only under `$XDG_RUNTIME_DIR/minimal-clipboard`, directory mode 0700 and database mode 0600. Stopping the service removes its history. Clearing history does not change the current clipboard. The first watch callback is dropped to avoid reading the preexisting clipboard (if no startup callback arrives, the first new copy is skipped instead).

**Password exclusions are best-effort, not a security guarantee.** Sensitive hints, known password-manager focused classes and unavailable metadata are rejected. Hints are optional and focus can race. Browser password fields, extensions and unmarked secrets can still be captured. Runtime memory can be swapped and same-user processes can access it. Disable before handling secrets:

```sh
systemctl --user disable --now minimal-clipboard.service
# Enable again when desired:
systemctl --user enable --now minimal-clipboard.service
```

Notification history keeps the last 100 non-transient notices in memory only, including notices suppressed by DND. Text lengths are bounded. History has no stored executable actions and clears on shell restart. Use the panel's confirmed Clear history button. Critical notices still bypass DND.

Edit shortcuts in `~/.config/hypr/keybinds.lua`. Run `hyprctl reload config-only` after saving, then `hyprctl configerrors`. See the [installation guide](../INSTALL.md) for optional clipboard and recorder shortcuts.

## Displays

Hyprland detects displays automatically. Keep machine-specific arrangements in your local `~/.config/hypr/monitors.lua`.
