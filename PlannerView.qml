pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "Planner.js" as Daily
import "Theme.js" as Theme

ColumnLayout {
    id: view
    required property var planner
    signal editorRequested()
    property int editing: -1
    property bool details: false
    property bool confirming: false
    property bool pm: false
    readonly property int minutes: parseTime(time.text, pm)
    spacing: 8

    function parseTime(value, afternoon) {
        if (!value) return -1
        if (!/^(0?[1-9]|1[0-2]):[0-5][0-9]$/.test(value)) return -2
        const parts = value.split(":")
        return (Number(parts[0]) % 12 + (afternoon ? 12 : 0)) * 60 + Number(parts[1])
    }

    function edit(index) {
        const task = planner.tasks[index]
        editing = index
        details = !!task
        confirming = false
        title.text = task?.title ?? ""
        priority.checked = task?.priority ?? false
        time.text = task ? Daily.timeLabel(task.minutes).split(" ")[0] : ""
        pm = !!task && task.minutes >= 720
        remind.checked = task?.remind ?? false
        editorRequested()
        title.forceActiveFocus()
        title.selectAll()
    }

    function submit() {
        if (!save.enabled) return
        planner.saveTask(editing, title.text, priority.checked, minutes, remind.checked)
        edit(-1)
    }

    component Field: TextField {
        id: field
        color: Theme.text
        placeholderTextColor: Theme.muted
        selectionColor: Theme.accent
        selectedTextColor: Theme.background
        font { family: Theme.font; pixelSize: Theme.fontSize }
        padding: 7
        background: Rectangle {
            color: Theme.surface
            radius: 4
            border.color: field.activeFocus ? Theme.accent : Theme.border
        }
        onAccepted: view.submit()
    }

    Text {
        Layout.fillWidth: true
        text: view.planner.error || (view.planner.completed + " of " + view.planner.tasks.length + " done today  ·  Resets at midnight")
        color: view.planner.error ? Theme.warning : Theme.muted
        font { family: Theme.font; pixelSize: Theme.fontSize }
        wrapMode: Text.WordWrap
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 3
        radius: 2
        color: Theme.border
        Rectangle {
            width: parent.width * view.planner.completed / Math.max(1, view.planner.tasks.length)
            height: parent.height
            color: Theme.accent
            radius: 2
        }
    }
    RowLayout {
        enabled: view.planner.ready
        Field {
            id: title
            Layout.fillWidth: true
            focus: true
            maximumLength: 160
            placeholderText: "Add a daily task"
        }
        FlatButton {
            text: view.editing >= 0 ? "Cancel" : view.details ? "Less" : "More"
            enabled: view.editing >= 0 || view.minutes !== -2
            onClicked: {
                if (view.editing >= 0) view.edit(-1)
                else view.details = !view.details
            }
        }
        FlatButton {
            id: save
            text: view.editing >= 0 ? "Save" : "Add"
            enabled: title.text.trim().length > 0 && view.minutes !== -2 && !view.confirming
            onClicked: view.submit()
        }
    }
    RowLayout {
        visible: view.details
        FlatButton {
            id: priority
            checkable: true
            text: checked ? "★ Priority" : "☆ Priority"
        }
        Field {
            id: time
            Layout.preferredWidth: 68
            placeholderText: "h:mm"
            maximumLength: 5
            Accessible.name: "Optional time"
        }
        FlatButton { text: view.pm ? "PM" : "AM"; onClicked: view.pm = !view.pm }
        FlatButton {
            id: remind
            enabled: view.minutes >= 0
            checkable: true
            text: checked && enabled ? "✓ Remind" : "Remind"
        }
    }
    Text {
        visible: view.minutes === -2
        text: "Use a time like 9:30 or clear the time."
        color: Theme.warning
        font { family: Theme.font; pixelSize: Theme.fontSize }
    }
    RowLayout {
        visible: view.editing >= 0
        FlatButton {
            text: view.confirming ? "Remove from every day?" : "Remove"
            onClicked: {
                if (!view.confirming) { view.confirming = true; return }
                view.planner.removeTask(view.editing)
                view.edit(-1)
            }
        }
        FlatButton { visible: view.confirming; text: "Keep"; onClicked: view.confirming = false }
    }
    Repeater {
        model: view.planner.tasks
        RowLayout {
            id: row
            required property var modelData
            required property int index
            Layout.fillWidth: true
            spacing: 4
            FlatButton {
                text: row.modelData.done ? "\uf14a" : "\uf096"
                font.pixelSize: Theme.iconSize
                Accessible.name: (row.modelData.done ? "Undo " : "Complete ") + row.modelData.title
                onClicked: view.planner.toggle(row.index)
            }
            Text {
                Layout.fillWidth: true
                text: (row.modelData.priority ? "★ " : "") + row.modelData.title
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                color: row.modelData.done ? Theme.muted : row.modelData.priority ? Theme.warning : Theme.text
                font { family: Theme.font; pixelSize: Theme.labelSize; strikeout: row.modelData.done }
                TapHandler { onTapped: view.planner.toggle(row.index) }
            }
            Text {
                text: (row.modelData.remind ? "\uf0f3 " : "") + Daily.timeLabel(row.modelData.minutes)
                color: Theme.muted
                font { family: Theme.font; pixelSize: Theme.smallSize }
            }
            FlatButton {
                text: "\uf040"
                Accessible.name: "Edit " + row.modelData.title
                onClicked: view.edit(row.index)
            }
        }
    }
}
