pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ColumnLayout {
    id: view
    required property var services
    property bool confirmClear: false
    property var entries: []
    property string message: ""
    readonly property string helper: Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/clipboard.py"
    readonly property var matches: entries.filter(row =>
        search.text.toLowerCase().trim().split(/\s+/).every(word => row.label.toLowerCase().includes(word)))
    readonly property var diagnostics: ({count: entries.length, matches: matches.length, focused: search.activeFocus, confirmClear: confirmClear})
    spacing: 8

    function setSearch(value: string): void { search.text = value }
    function activate(operation: string): bool {
        if (action.running || history.running) return false
        const row = matches[list.currentIndex]
        if (operation === "clear" ? !confirmClear : confirmClear || !row) return false
        message = ""
        action.command = ["python3", helper, operation, operation === "clear" ? "--confirm" : row.token]
        action.running = true
        return true
    }

    Process {
        id: history
        command: ["python3", view.helper, "list"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try { view.entries = JSON.parse(text) }
                catch (_) {
                    view.entries = []
                    view.message = "Could not read clipboard history"
                }
            }
        }
    }
    Process {
        id: action
        onExited: code => {
            if (code === 0 && command[2] !== "delete") {
                view.services.closePopup()
                return
            }
            if (code !== 0) view.message = "History changed or action failed. Try again."
            view.confirmClear = false
            history.running = true
        }
    }

    TextField {
        id: search
        Layout.fillWidth: true
        focus: true
        Component.onCompleted: forceActiveFocus()
        placeholderText: "Search text or images"
        color: Theme.text
        placeholderTextColor: Theme.muted
        font { family: Theme.font; pixelSize: Theme.fontSize }
        background: Rectangle { color: Theme.surface; radius: 6; border.color: Theme.border }
        onTextChanged: {
            view.confirmClear = false
            list.positionViewAtBeginning()
        }
        Keys.onDownPressed: list.incrementCurrentIndex()
        Keys.onUpPressed: list.decrementCurrentIndex()
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Delete && event.modifiers & Qt.ShiftModifier) {
                event.accepted = true
                view.activate("delete")
            } else if (event.key === Qt.Key_Escape && view.confirmClear) {
                view.confirmClear = false
                event.accepted = true
            }
        }
        onAccepted: view.activate(view.confirmClear ? "clear" : "copy")
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 320
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: view.matches
        onModelChanged: currentIndex = view.matches.length ? 0 : -1
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property int index
            required property var modelData
            width: list.width
            height: modelData.image ? 64 : 36
            radius: 6
            color: ListView.isCurrentItem ? Theme.selected : mouse.containsMouse ? Theme.hover : "transparent"
            MouseArea {
                id: mouse
                anchors.fill: parent
                hoverEnabled: true
                onClicked: {
                    list.currentIndex = row.index
                    view.activate("copy")
                }
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 9
                anchors.rightMargin: 12
                spacing: 10
                Loader {
                    active: row.modelData.image
                    visible: active
                    Layout.preferredWidth: 72
                    Layout.preferredHeight: 48
                    sourceComponent: Image {
                        id: preview
                        fillMode: Image.PreserveAspectFit
                        cache: false
                        Process {
                            command: ["python3", view.helper, "thumbnail", row.modelData.token]
                            running: true
                            stdout: StdioCollector { onStreamFinished: preview.source = text.trim() }
                        }
                    }
                }
                Text {
                    Layout.fillWidth: true
                    text: row.modelData.label
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: Theme.text
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
                FlatButton {
                    focusPolicy: Qt.NoFocus
                    text: "\uf00d"
                    Accessible.name: "Delete entry"
                    enabled: !view.confirmClear
                    onClicked: {
                        list.currentIndex = row.index
                        view.activate("delete")
                    }
                }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: !list.count
            text: history.running ? "Reading history…" : view.entries.length ? "No matches" : "Clipboard history is empty"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    Text {
        visible: text.length > 0
        text: view.message
        color: Theme.warning
        font { family: Theme.font; pixelSize: Theme.smallSize }
    }
    RowLayout {
        Layout.fillWidth: true
        Text {
            Layout.fillWidth: true
            text: view.confirmClear ? "Clear all history?" : "Enter to copy · Shift+Del to remove"
            elide: Text.ElideRight
            color: view.confirmClear ? Theme.warning : Theme.muted
            font { family: Theme.font; pixelSize: Theme.smallSize }
        }
        FlatButton {
            visible: view.confirmClear
            text: "Cancel"
            focusPolicy: Qt.NoFocus
            onClicked: view.confirmClear = false
        }
        FlatButton {
            enabled: view.entries.length > 0
            text: view.confirmClear ? "Clear all" : "Clear history"
            focusPolicy: Qt.NoFocus
            onClicked: {
                if (view.confirmClear) view.activate("clear")
                else view.confirmClear = true
            }
        }
    }
}
