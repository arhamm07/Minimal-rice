import QtQuick
import Quickshell
import Quickshell.Io
import "Planner.js" as Daily

QtObject {
    id: planner
    required property date now
    property var state: null
    property string error: ""
    readonly property bool ready: state !== null
    readonly property var tasks: state?.tasks ?? []
    readonly property int completed: tasks.filter(t => t.done).length
    readonly property string day: Qt.formatDate(now, "yyyy-MM-dd")
    signal reminder(string title)

    readonly property FileView file: FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state")
            + "/minimal-shell/planner.json"
        printErrors: false
        atomicWrites: true
        onLoaded: planner.restore(text())
        onLoadFailed: reason => {
            if (reason === FileViewError.FileNotFound) planner.restore(null)
            else planner.error = "Could not read planner.json"
        }
        onSaveFailed: planner.error = "Changes unsaved. Check planner.json permissions."
        onSaved: if (planner.ready) planner.error = ""
    }

    function restore(text) {
        try {
            state = Daily.load(text, day)
        } catch (_) {
            state = null
            error = "Invalid planner.json. File left untouched."
            return
        }
        refresh()
    }

    onNowChanged: refresh()
    function refresh(edited = false) {
        if (!ready) return
        const result = Daily.advance(state, Qt.formatDate(now, "yyyy-MM-dd"), now.getHours() * 60 + now.getMinutes())
        if (edited || result.changed) {
            state = Object.assign({}, state, { tasks: state.tasks.slice() })
            file.setText(JSON.stringify(state))
        }
        for (const title of result.reminders) reminder(title)
    }

    function saveTask(index, title, priority, minutes, remind) {
        if (!ready || !title.trim()) return
        const old = tasks[index]
        const task = { id: old?.id ?? state.nextId++, title: title.trim(), priority, minutes, remind: remind && minutes >= 0,
            done: old?.done ?? false, notified: old?.minutes === minutes && old.notified }
        if (index < 0) tasks.push(task)
        else tasks[index] = task
        refresh(true)
    }

    function toggle(index) {
        if (!tasks[index]) return
        tasks[index].done = !tasks[index].done
        refresh(true)
    }

    function removeTask(index) {
        if (!tasks[index]) return
        tasks.splice(index, 1)
        refresh(true)
    }
}
