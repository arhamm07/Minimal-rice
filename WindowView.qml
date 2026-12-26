pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Hyprland
import "WindowOrder.js" as Order

ColumnLayout {
    id: view
    required property var services
    required property bool overview
    spacing: 10
    readonly property var windows: Order.sorted(Hyprland.toplevels.values.filter(w => w.wayland),
                                               services.recentWindows, overview)
    readonly property var entries: windows.filter(w => {
        const text = [w.title, w.wayland?.appId, w.workspace?.name].join(" ").toLowerCase()
        return text.includes(search.text.trim().toLowerCase())
    })
    readonly property var diagnostics: ({count: windows.length, matches: entries.length, index: list.currentIndex})
    function step(delta: int): void {
        list.currentIndex = Order.next(list.currentIndex, delta, entries.length)
        if (list.currentIndex >= 0) list.positionViewAtIndex(list.currentIndex, ListView.Contain)
    }
    function choose(index: int): void {
        const target = entries[index]?.wayland
        services.closePopup()
        if (target) target.activate()
    }
    function accept(): void { choose(list.currentIndex) }
    Component.onCompleted: {
        if (overview) search.forceActiveFocus()
        else {
            list.forceActiveFocus()
            list.currentIndex = Math.max(0, entries.findIndex(w => w.activated))
            step(services.switchDirection)
        }
    }
    TextField {
        id: search
        visible: view.overview
        Layout.fillWidth: true
        placeholderText: "Search windows, apps or workspaces"
        color: Theme.text
        placeholderTextColor: Theme.muted
        font { family: Theme.font; pixelSize: Theme.fontSize }
        background: Rectangle { color: Theme.surface; radius: 6; border.color: search.activeFocus ? Theme.accent : Theme.border }
        onTextChanged: list.currentIndex = view.entries.length ? 0 : -1
        Keys.onDownPressed: view.step(1)
        Keys.onUpPressed: view.step(-1)
        Keys.onReturnPressed: if (view.entries.length) view.accept()
        Keys.onEnterPressed: if (view.entries.length) view.accept()
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: Math.min(420, Math.max(58, contentHeight))
        model: view.entries
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        Keys.onDownPressed: view.step(1)
        Keys.onUpPressed: view.step(-1)
        Keys.onReturnPressed: view.accept()
        Keys.onEnterPressed: view.accept()
        Keys.onReleased: event => {
            if (!view.overview && event.key === Qt.Key_Alt && !event.isAutoRepeat) view.accept()
        }
        Text {
            visible: !list.count
            anchors.centerIn: parent
            text: view.windows.length ? "No matching windows" : "No windows open"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        delegate: Column {
            id: row
            required property var modelData
            required property int index
            readonly property string app: modelData?.wayland?.appId ?? ""
            readonly property var desktop: app ? DesktopEntries.heuristicLookup(app) : null
            readonly property string workspace: modelData?.workspace?.name ?? "–"
            readonly property bool chosen: ListView.isCurrentItem
            width: list.width
            Text {
                visible: view.overview && (row.index === 0 || view.entries[row.index-1]?.workspace?.id !== row.modelData?.workspace?.id)
                topPadding: 9
                bottomPadding: 6
                text: "Workspace " + row.workspace
                textFormat: Text.PlainText
                color: Theme.accent
                font { family: Theme.font; pixelSize: Theme.fontSize; weight: Font.DemiBold }
            }
            Rectangle {
                width: parent.width
                height: 54
                radius: 6
                color: row.chosen ? Theme.selected : hit.containsMouse ? Theme.hover : "transparent"
                RowLayout {
                    anchors { fill: parent; leftMargin: 10; rightMargin: 14 }
                    spacing: 12
                    Image {
                        source: Quickshell.iconPath(row.desktop?.icon || row.app.toLowerCase(), "application-x-executable")
                        sourceSize { width: 28; height: 28 }
                        Layout.preferredWidth: 28
                        Layout.preferredHeight: 28
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.preferredWidth: 0
                        spacing: 2
                        Text {
                            Layout.fillWidth: true
                            text: row.modelData?.title || row.app || "Untitled"
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: row.chosen ? Theme.accent : Theme.text
                            font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: row.desktop?.name || row.app
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: Theme.muted
                            font { family: Theme.font; pixelSize: Theme.smallSize }
                        }
                    }
                    Text {
                        text: view.overview ? (row.modelData?.activated ? "Active" : "") : "WS " + row.workspace
                        textFormat: Text.PlainText
                        color: Theme.muted
                        font { family: Theme.font; pixelSize: Theme.smallSize }
                    }
                }
                MouseArea {
                    id: hit
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: view.choose(row.index)
                }
            }
        }
    }
}
