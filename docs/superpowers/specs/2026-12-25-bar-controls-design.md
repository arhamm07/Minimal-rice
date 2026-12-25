# Bar controls

Make the common controls one click away while preserving the split bar, theme and keyboard shortcuts.

## Approaches

Reuse the existing Quickshell popup and load one panel at a time. This keeps focus and dismissal consistent and avoids additional services. Independent windows would allow simultaneous panels but require separate focus and lifetime management.

## Click behavior

- The active workspace toggles the full control center in the middle of its monitor. Other workspaces switch as usual.
- Wi-Fi and a new Bluetooth icon open only their respective device settings under the right side of the bar. Close returns to the desktop. From inside the control center, device pages stay centered and Back restores the controls.
- Left-click volume for a slider and mute control. Right-click toggles mute and scrolling changes volume.
- Battery opens charge, status, estimated time, power draw and health. Hide unavailable readings and keep the button hidden on systems without a battery.

Keep Escape and outside-click dismissal. Use the existing audio and battery services and load details only on demand. Leave unrelated panels alone. Verify popup placement, navigation and missing hardware behavior.
