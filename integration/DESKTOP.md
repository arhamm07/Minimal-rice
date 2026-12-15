# Scrolling tiling, notifications, idle and terminal

## Native scrolling

Hyprland 0.57.2 has its own scrolling layout. No plugin, niri session, package or extra layout daemon was installed. `~/.config/hypr/minimal-scrolling.lua` is loaded last, overriding the base theme's dwindle layout. A horizontal tape grows as new columns appear. Columns start at half-screen width, while a single column fills the display. Focus pans only enough to bring a column into view, without wrapping at the ends. Existing monitor/workspace banks, workspace shortcuts, launchers, vertical focus and three-finger workspace gesture remain intact.

| Shortcut | Action |
| --- | --- |
| Super + Left / Right | Focus previous/next column on this display |
| Super + Up / Down | Existing vertical focus, useful in stacked columns |
| Super + Shift + Left / Right | Reorder the current column |
| Super + Minus / Equal | Cycle column width through 1/3, 1/2, 2/3 and full |
| Super + J | Center the current column, replacing dwindle-only split toggle |
| Super + [ | Consume the current window into the previous column |
| Super + ] | Expel the current window to its own column |
| Super + F | Toggle layout-aware fullscreen |
| Super + Alt + Left / Right | Focus the adjacent monitor |
| Super + L | Lock using the shared helper |

This is Hyprland's native niri-style scrolling, not a complete reproduction of every niri behavior. No new touchpad gesture was added. Super+P still invokes the old pseudo action, which is not meaningful for this layout.

Live acceptance created three owned Kitty windows on empty workspace 5, verified equal-width columns and tape movement, cycled width, consumed/expelled a window, and exercised swap, center and fullscreen. Owned windows were terminated, previous active workspaces restored and the original window refocused. `tests/check_scrolling.py` repeats this and briefly changes workspace focus, so run when convenient. Results: `measurements/scrolling.json`.

## Native notifications

`Notifications.qml` owns `org.freedesktop.Notifications` inside the existing shell process. It uses a single lazily created stack on the focused display, never requests keyboard focus and destroys its surface when empty. It has plain-text summaries/bodies, clickable application actions, a dismiss button and urgency-colored borders. No external images, notification sound, extra daemon or on-disk history is implemented. Message text is not logged by this component.

Click the bar's bell to toggle Do Not Disturb. Right-click it to dismiss all current notifications. DND drops new noncritical notices, while critical notices bypass it. It does not retrospectively hide existing messages. A count shows currently tracked notices. DND resets to off on shell reload/restart.

Normal default timeout is six seconds. Positive app timeouts are honored; zero-timeout and critical notices remain until dismissed or closed by their application. Up to 32 notices are retained in memory, with oldest-first expiry under pressure, including critical notices at the cap. The stack can be scrolled when taller than the screen. The installed Quickshell 0.3.2 implementation exposes app timeouts in milliseconds despite its header describing seconds, verified against implementation and live finite-timeout tests. Changed-content replacements update in place and restart expiry. Identical replacements emit no property-change signal in this API, so they do not restart the timer. Action invocation is wired to the native notification action, but full pointer/keyboard traversal remains a manual acceptance item. Inline replies, markup, hyperlink/image rendering and persistence capabilities are explicitly disabled.

`tests/check_notifications.py` requires an empty stack and exercises real D-Bus capability reporting, mapping at y=48, expiry, replacement, zero-timeout persistence, critical persistence, client close, dismissal, DND and critical bypass, a 36-message pressure test with exactly 32 retained, and final surface destruction. It closes only its own notices. Results: `measurements/notifications.json`. A separate owned preview was visually checked with a rendered action button.

## Idle and locking

The existing packaged `hypridle.service` is enabled under `graphical-session.target`. Only one idle daemon runs. Its config is `~/.config/hypr/hypridle.conf`:

- 10 minutes idle: request session lock.
- 15 minutes idle: turn screens off with compositor DPMS, wake them on input.
- Before system sleep: request lock and hold logind's delay inhibitor until Hyprland reports the session locked (`inhibit_sleep = 3`).
- After sleep: enable DPMS.
- No automatic suspend, dimming, lid-policy changes, polling loop or ignored media inhibitors.

The shell's Lock action, Super+L and Hypridle share `~/.local/bin/minimal-lock`. It avoids a duplicate hyprlock and uses `flock` to serialize simultaneous requests. The same matching lock theme is explicitly selected. Existing logind lid policy and authentication configuration are unchanged.

Startup logs verified two listeners, no parse errors, working Wayland/D-Bus registration, and sleep inhibition until the session is locked. The helper was tested using a mocked locker without actually locking. **Real lock/unlock passed on December 15, 2026**: Wayland acknowledged the lock, both display surfaces were configured, PAM authentication succeeded and the locker exited normally. Hypridle observed lock/unlock and released/reacquired its sleep delay inhibitor. Logind LockedHint did not reflect the observed lock, so acceptance uses the locker and Wayland event logs instead. Sleep/resume and DPMS-off remain manual checks. Evidence: `measurements/reliability.json`. Inhibitor support does not by itself prove a successful real sleep/wake cycle.

Disable automatic idle behavior if needed: `systemctl --user disable --now hypridle.service`. The manual shortcut and shell lock remain available. Re-enable with `systemctl --user enable --now hypridle.service`.

## Kitty and Zsh

`~/.config/kitty/kitty.conf` includes `minimal-slate.conf`: slate/sage foreground/background, selection, cursor, tabs and a complete ANSI palette, using the existing JetBrainsMono Nerd Font font. No transparency or image backgrounds. Existing personal config content is preserved, but the appended include intentionally takes precedence for overlapping appearance options. A single guarded source line in `~/.zshrc` loads `~/.config/zsh/minimal-prompt.zsh` before the managed Conda block. Conda, fnm and zoxide initialization are preserved. The native Zsh prompt displays up to three path components in sage, a muted `›` on success and a rose exit code on failure. It invokes no external command when redrawing. It leaves existing non-default prompts, SSH sessions, root, `NO_COLOR` and dumb/Linux terminals alone.

Open a new Kitty with Super+Q for both changes. To undo just the prompt, remove the `minimal-prompt.zsh` source line from `~/.zshrc` and open a new shell. The installer saves any existing `.zshrc` in the private backup directory and skips shell setup when `.zshrc` is absent.

Existing Kitty can reload its colors with Ctrl+Shift+F5. This does not reload the shell prompt. Kitty's real config parser accepted the explicit installed config and reported RGB (21,27,33) background and (211,220,226) foreground. The scrolling acceptance windows also used the new terminal config.

## Reapplication, sources and rollback

Run `python3 integration/apply-desktop.py`, then `hyprctl reload config-only`. Restart Hypridle after config edits with `systemctl --user restart hypridle.service`. The installer does not enable services or reload the compositor itself. Unknown stock horizontal-focus/split bindings cause a pre-write abort rather than guessing. Repeated application avoids duplicate includes and bindings. Backups and an existence manifest are saved under `~/minimal-desktop-backup-<timestamp>/`.

The live installer preserves the monitor mapping and unrelated bindings byte-for-byte, replacing only the two horizontal focus bindings and obsolete split toggle, then appending the scrolling include and lock binding. Included files are intentionally replaced on reapplication. Review personal edits before running it again.

To revert layout, remove the scrolling include and restore only the three replaced bindings from the backup, then reload config-only. Remove the added Super+L binding only if reverting the lock shortcut too. Restore or remove the other files according to the backup manifest. Avoid restoring the entire Hyprland backup over later unrelated edits. To remove native notifications, remove `Notifications` and `notificationService` from `shell.qml` and the notification BarButton from `Bar.qml`, then restart the shell. Do not install a competing notification daemon while this component owns the bus name.

Primary references used were the upstream `hyprwm/hyprland-wiki` scrolling-layout, dispatchers and hypridle docs, Hyprland v0.57.2 Lua dispatcher implementation, Quickshell v0.3.2 notification server/notification implementation, and installed Kitty documentation. No compatibility assumptions based on older Hyprland config syntax were used.
