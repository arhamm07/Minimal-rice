pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ColumnLayout {
    id: view
    spacing: 8
    property var catalog: ({names: [], rows: []})
    property string message: ""
    property string emptyText: "Reading ~/.venvs…"
    property int group: 0
    readonly property var categories: ["Environments", "Packages", "Python", "Maintenance"]
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var matches: {
        const rows = catalog.rows[Math.max(0, environment.currentIndex)] || []
        if (!query) return rows.filter(row => row.group === group)
        const exact = rows.filter(row => row.aliases === query)
        if (exact.length) return exact
        const terms = query.split(/\s+/)
        return rows.filter(row => {
            const text = [row.command, row.hint, row.aliases, categories[row.group]].join(" ").toLowerCase()
            return terms.every(word => text.includes(word))
        })
    }
    readonly property var diagnostics: ({count: matches.length, focused: search.activeFocus, environments: catalog.names.length})
    onMatchesChanged: {
        list.currentIndex = matches.length ? 0 : -1
        list.positionViewAtBeginning()
        message = ""
    }
    function copyAt(index: int): void {
        const row = matches[index]
        if (!row || copy.running) return
        list.currentIndex = index
        copy.command = ["wl-copy", "--type", "text/plain;charset=utf-8", "--", row.command]
        copy.running = true
    }
    Process {
        command: ["python3", Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/uv_reference.py"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    view.catalog = JSON.parse(text)
                    view.emptyText = "No matching commands"
                } catch (_) { view.emptyText = "Could not read ~/.venvs" }
            }
        }
    }
    Process {
        id: copy
        onExited: code => {
            view.message = code === 0 ? "Copied to clipboard" : "Copy failed · check wl-copy"
            feedback.restart()
        }
    }
    Timer { id: feedback; interval: 1600; onTriggered: view.message = "" }
    RowLayout {
        Layout.fillWidth: true
        TextField {
            id: search
            Layout.fillWidth: true
            implicitHeight: 34
            placeholderText: "Search all commands"
            placeholderTextColor: Theme.muted
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.fontSize }
            background: Rectangle {
                color: Theme.surface
                radius: 5
                border.color: search.activeFocus ? Theme.accent : Theme.border
            }
            focus: true
            Component.onCompleted: forceActiveFocus()
            Keys.onDownPressed: list.incrementCurrentIndex()
            Keys.onUpPressed: list.decrementCurrentIndex()
            onAccepted: view.copyAt(list.currentIndex)
        }
        FlatComboBox {
            id: environment
            Accessible.name: "Python environment"
            visible: count > 0
            Layout.preferredWidth: 156
            model: view.catalog.names
            onActivated: search.forceActiveFocus()
        }
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 3
        Repeater {
            model: view.categories
            delegate: FlatButton {
                id: tab
                required property int index
                required property string modelData
                Layout.fillWidth: true
                text: modelData
                padding: 6
                background: Rectangle {
                    radius: 4
                    color: view.group === tab.index && !view.query ? Theme.selected : tab.hovered ? Theme.hover : "transparent"
                }
                onClicked: {
                    view.group = index
                    search.clear()
                    search.forceActiveFocus()
                }
            }
        }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 300
        clip: true
        model: view.matches
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property var modelData
            required property int index
            readonly property bool selected: ListView.isCurrentItem
            height: Math.max(50, description.implicitHeight + 12)
            width: list.width - 10
            radius: 5
            color: hit.containsMouse ? Theme.hover : selected ? Theme.selected : "transparent"
            Column {
                id: description
                anchors { verticalCenter: parent.verticalCenter; left: parent.left; leftMargin: 8; right: symbol.left; rightMargin: 6 }
                spacing: 3
                Text {
                    width: parent.width
                    text: row.modelData.command
                    textFormat: Text.PlainText
                    wrapMode: Text.WrapAnywhere
                    color: row.modelData.caution ? Theme.warning : row.selected ? Theme.accent : Theme.text
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
                Text {
                    width: parent.width
                    text: row.modelData.hint
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: Theme.muted
                    font { family: Theme.font; pixelSize: Theme.smallSize }
                }
            }
            Text {
                id: symbol
                anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter }
                text: row.modelData.caution ? "!" : "\uf0c5"
                color: row.modelData.caution ? Theme.warning : Theme.accent
                opacity: row.selected || hit.containsMouse || row.modelData.caution ? 1 : 0
                font { family: Theme.iconFont; pixelSize: Theme.iconSize }
            }
            MouseArea {
                id: hit
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: { search.forceActiveFocus(); view.copyAt(row.index) }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: !list.count
            text: !view.query && view.group === 1 && view.catalog.rows.length && !environment.count
                ? "Create an environment in ~/.venvs first" : view.emptyText
            font { family: Theme.font; pixelSize: Theme.fontSize }
            color: Theme.muted
        }
    }
    Text {
        Layout.fillWidth: true
        text: view.message || (environment.count ? "↑↓  Navigate    Enter  Copy    Esc  Close" : "No environments found in ~/.venvs")
        color: view.message ? Theme.accent : Theme.muted
        font { family: Theme.font; pixelSize: Theme.smallSize }
    }
}
