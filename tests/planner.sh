#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
qs=$(command -v qs || echo "$HOME/.local/bin/qs")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp *.qml *.js "$tmp/"
mkdir -m700 "$tmp/run"
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
ShellRoot {
    Planner { id: p; now: Quickshell.env("CHECK_RELOAD") === "1" ? new Date(2026,11,26,9,0) : new Date(2026,11,22,8,0) }
    Window {
        visible: true; width: 400; height: 620
        PlannerView { id: view; width: 372; planner: p }
        CalendarView { visible: false; width: 372; planner: p }
    }
    function check(ok, label) { if (!ok) throw Error(label) }
    Timer {
        interval: 250; running: true
        onTriggered: {
            if (Quickshell.env("CHECK_RELOAD") === "1") {
                check(p.ready && p.tasks.length === 26 && p.tasks[0].title === "Run", "restart")
                check(p.state.history["2026-12-22"][0].done, "saved history")
                console.log("RELOAD_OK")
                Qt.quit()
                return
            }
            check(p.ready, "missing file")
            check(view.implicitHeight > 0, "layout")
            check(view.parseTime("12:30", false) === 30 && view.parseTime("1:15", true) === 795 && view.parseTime("13:00", true) === -2, "12-hour input")
            p.saveTask(-1, "Walk", true, 540, true)
            p.saveTask(-1, "Read", false, -1, false)
            p.toggle(0)
            const saved = JSON.stringify(p.state)
            p.restore(saved)
            check(p.completed === 1, "same day reload")
            p.now = new Date(2026,11,23,0,0)
            check(p.tasks.length === 2 && p.completed === 0, "midnight")
            check(p.tasks[0].priority && p.tasks[0].minutes === 540, "schedule")
            p.now = new Date(2026,11,22,23,59)
            check(p.completed === 1, "clock rollback")
            p.now = new Date(2026,11,23,0,0)
            p.saveTask(0, "Run", true, 540, true)
            const past = p.state.history["2026-12-22"]
            check(past[0].done && past[0].title === "Walk", "history")
            p.now = new Date(2026,11,26,9,0)
            check(!p.state.history["2026-12-24"], "skipped day")
            check(p.tasks[0].notified, "reminder")
            p.refresh()
            check(outer.count === 1, "duplicate reminder")
            p.removeTask(1)
            check(p.tasks.length === 1, "delete")
            for (let i = 0; i < 25; i++) p.saveTask(-1, "Extra " + i, false, -1, false)
            view.edit(25)
            finish.start()
        }
    }
    Timer {
        id: finish; interval: 120
        onTriggered: {
            check(view.implicitHeight > 620 && outer.scrolled, "long list editor")
            p.restore("invalid")
            check(!p.ready && p.error, "invalid storage")
            console.log("CHECKLIST_OK")
            Qt.quit()
        }
    }
    id: outer
    property bool scrolled: false
    Connections { target: view; function onEditorRequested() { outer.scrolled = true } }
    property int count: 0
    Connections { target: p; function onReminder(title) { outer.count++ } }
}
QML
run_shell() {
    env -u WAYLAND_DISPLAY -u DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen QT_QPA_PLATFORMTHEME=generic QT_QUICK_BACKEND=software XDG_RUNTIME_DIR="$tmp/run" XDG_STATE_HOME="$tmp/state" HOME="$tmp" timeout 5 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
}
run_shell
grep -q CHECKLIST_OK "$tmp/log"
test -s "$tmp/state/minimal-shell/planner.json"
CHECK_RELOAD=1 run_shell
grep -q RELOAD_OK "$tmp/log"
