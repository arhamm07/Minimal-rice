pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ColumnLayout {
    id: view
    spacing: 8
    property var entries: []
    property string emptyText: "Reading shortcuts…"
    readonly property var matches: entries.filter(row => {
        const line = (row.group + " " + row.keys + " " + row.label).toLowerCase()
        return search.text.toLowerCase().trim().split(/\s+/).every(word => line.includes(word))
    })
    readonly property var diagnostics: ({count: entries.length, matches: matches.length, focused: search.activeFocus})

    Process {
        command: ["python3", Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/shortcuts.py"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    view.entries = JSON.parse(text)
                    view.emptyText = view.entries.length ? "No matching shortcuts" : "No labeled shortcuts in keybinds.lua"
                } catch (_) { view.emptyText = "Could not read keybinds.lua" }
            }
        }
    }
    TextField {
        id: search
        focus: true
        Component.onCompleted: forceActiveFocus()
        Layout.fillWidth: true
        placeholderText: "Search actions or keys"
        color: Theme.text
        placeholderTextColor: Theme.muted
        font { family: Theme.font; pixelSize: Theme.fontSize }
        background: Rectangle { color: Theme.surface; radius: 4; border.color: Theme.border }
        Keys.onDownPressed: list.incrementCurrentIndex()
        Keys.onUpPressed: list.decrementCurrentIndex()
        onTextChanged: list.positionViewAtBeginning()
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 364
        clip: true
        model: view.matches
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        section.property: "group"
        section.delegate: Text {
            required property string section
            text: section
            textFormat: Text.PlainText
            topPadding: 9
            bottomPadding: 5
            color: Theme.accent
            font { family: Theme.font; pixelSize: Theme.smallSize }
        }
        delegate: Rectangle {
            id: row
            required property var modelData
            width: list.width
            height: 27
            radius: 3
            color: ListView.isCurrentItem ? Theme.selected : "transparent"
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 6
                anchors.rightMargin: 12
                Text {
                    Layout.fillWidth: true
                    text: row.modelData.label
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: Theme.text
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
                Text {
                    text: row.modelData.keys
                    textFormat: Text.PlainText
                    color: Theme.accent
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: !list.count
            text: view.emptyText
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
}
