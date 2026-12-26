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
    readonly property var categories: ["All", ...new Set(entries.map(row => row.group))]
    readonly property var matches: entries.filter(row => {
        if (category.currentIndex > 0 && row.group !== category.currentText) return false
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
    RowLayout {
        Layout.fillWidth: true
        TextField {
            id: search
            focus: true
            Component.onCompleted: forceActiveFocus()
            Layout.fillWidth: true
            placeholderText: "Search actions or keys"
            color: Theme.text
            placeholderTextColor: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
            background: Rectangle { color: Theme.surface; radius: 4; border.color: search.activeFocus ? Theme.accent : Theme.border }
            Keys.onDownPressed: list.incrementCurrentIndex()
            Keys.onUpPressed: list.decrementCurrentIndex()
            onTextChanged: list.positionViewAtBeginning()
        }
        FlatComboBox {
            id: category
            Layout.preferredWidth: 190
            Accessible.name: "Shortcut category"
            model: view.categories
            onActivated: { list.currentIndex = 0; list.positionViewAtBeginning() }
        }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 364
        clip: true
        model: view.matches
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        delegate: Column {
            id: row
            required property var modelData
            required property int index
            readonly property bool selected: ListView.isCurrentItem
            width: list.width
            Text {
                visible: row.index === 0 || view.matches[row.index - 1]?.group !== row.modelData.group
                text: row.modelData.group
                textFormat: Text.PlainText
                topPadding: 9
                bottomPadding: 5
                color: Theme.accent
                font { family: Theme.font; pixelSize: Theme.fontSize; weight: Font.DemiBold }
            }
            Rectangle {
                width: row.width
                height: 34
                radius: 5
                color: row.selected ? Theme.selected : mouse.hovered ? Theme.hover : "transparent"
                HoverHandler { id: mouse }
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
                    Row {
                        spacing: 4
                        Repeater {
                            model: row.modelData.keys.split(" + ")
                            delegate: Rectangle {
                                required property string modelData
                                width: Math.max(24, cap.implicitWidth + 12)
                                height: 23
                                radius: 5
                                color: Theme.surface
                                border.color: Theme.border
                                Text {
                                    id: cap
                                    anchors.centerIn: parent
                                    text: parent.modelData
                                    textFormat: Text.PlainText
                                    color: Theme.accent
                                    font { family: Theme.font; pixelSize: Theme.smallSize }
                                }
                            }
                        }
                    }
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
