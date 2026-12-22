# Daily checklist implementation plan

Use native execution in an isolated workspace. The popup, bar and calendar share one data model, so build and test them in sequence.

## 1. Preserve the routine and reset progress

- [x] Write failing tests for midnight, same-day restart, missed days, renamed tasks and one reminder per task per day.
- [x] Build the date and task logic in Planner.js. On a new local date, save the previous checklist in history, then clear completion and reminder flags. Keep names, priorities and schedules.
- [x] Connect Planner.qml to the existing minute clock in shell.qml. Save changes atomically under the user’s local state directory. Test missing and invalid files with temporary data.

## 2. Make the checklist quick to use

- [x] Add a checklist icon and daily count to Bar.qml. Register the popup in shell.qml and PopupPanel.qml. Bind Super + T in both copies of keybinds.lua.
- [x] Build PlannerView.qml with keyboard entry, checkboxes, edit and confirmed removal. Keep priority, time and optional reminders out of the way until needed.
- [x] Let CalendarView.qml show read-only results for recorded days. Check that later edits leave earlier records intact.

## 3. Verify the desktop integration

- [x] Test empty, populated and long lists offscreen with temporary state. Verify same-day reload and midnight rollover without changing the system clock.
- [x] Run the repository tests, Hyprland config validation and git diff --check. Review the changes and check shell logs after installation.
- [x] Document the shortcut and daily reset in README.md. Leave changes uncommitted.
