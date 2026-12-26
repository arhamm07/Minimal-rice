pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

PanelWindow {
    id: panel
    required property var service
    property bool confirmClear: false
    // The history is newest first. Map preserves that order across apps and within each app.
    readonly property var grouped: {
        const groups = new Map()
        for (const item of service.history) {
            if (!groups.has(item.app)) groups.set(item.app, [])
            groups.get(item.app).push(item)
        }
        const rows = []
        for (const items of groups.values())
            items.forEach((item, index) => rows.push({item, count: index === 0 ? items.length : 0}))
        return rows
    }
    anchors { top: true; right: true }
    margins { top: Theme.barSpace; right: Theme.barGap }
    implicitWidth: Math.min(420, screen ? screen.width - 16 : 420)
    implicitHeight: Math.min(560, screen ? screen.height - 64 : 560)
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "minimal-notification-history"
    focusable: true
    color: "transparent"
    Rectangle { anchors.fill: parent; color: Theme.background; radius: 8; border.color: Theme.border }
    HyprlandFocusGrab {
        windows: [panel]
        active: true
        onCleared: panel.service.historyOpen = false
    }
    FocusScope {
        anchors { fill: parent; margins: 12 }
        focus: true
        Keys.onEscapePressed: panel.service.historyOpen = false
        Column {
            id: heading
            width: parent.width
            spacing: 8
            Row {
                spacing: 10
                Text { text: "\uf0f3"; color: Theme.accent; font { family: Theme.iconFont; pixelSize: 17 } }
                Text { text: "Notifications"; color: Theme.text; font { family: Theme.font; pixelSize: Theme.headingSize; weight: Font.DemiBold } }
            }
            Row {
                spacing: 6
                FlatButton { text: panel.service.doNotDisturb ? "DND on" : "DND off"; onClicked: panel.service.toggleDnd() }
                FlatButton {
                    text: panel.confirmClear ? "Confirm clear" : "Clear history"
                    enabled: panel.service.history.length > 0
                    onClicked: {
                        if (panel.confirmClear) { panel.service.clearHistory(); panel.confirmClear = false; }
                        else panel.confirmClear = true;
                    }
                }
                FlatButton { text: "Close"; onClicked: panel.service.historyOpen = false }
            }
        }
        ListView {
            id: list
            anchors { top: heading.bottom; topMargin: 12; bottom: parent.bottom; left: parent.left; right: parent.right }
            clip: true
            spacing: 8
            model: panel.grouped
            ScrollBar.vertical: ScrollBar {}
            Text {
                anchors.centerIn: parent
                visible: list.count === 0
                text: "No notifications yet"
                color: Theme.muted
                font.family: Theme.font
            }
            delegate: Rectangle {
                id: card
                required property var modelData
                width: list.width
                height: contents.implicitHeight + 16
                color: Theme.surface
                radius: 6
                Column {
                    id: contents
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                    spacing: 6
                    Row {
                        width: parent.width
                        spacing: 6
                        Text {
                            width: parent.width - timestamp.width - parent.spacing
                            text: card.modelData.count ? card.modelData.item.app + (card.modelData.count > 1 ? "  (" + card.modelData.count + ")" : "") : "↳"
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: Theme.accent
                            font { family: Theme.font; pixelSize: Theme.fontSize; weight: Font.DemiBold }
                        }
                        Text {
                            id: timestamp
                            text: Qt.formatDateTime(card.modelData.item.time, "h:mm AP")
                            color: Theme.muted
                            font { family: Theme.font; pixelSize: Theme.smallSize }
                        }
                    }
                    Text {
                        width: parent.width
                        text: card.modelData.item.summary
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                        color: Theme.text
                        font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
                    }
                    Text {
                        width: parent.width
                        text: card.modelData.item.body
                        visible: text !== ""
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        maximumLineCount: 5
                        elide: Text.ElideRight
                        color: Theme.muted
                        font { family: Theme.font; pixelSize: Theme.fontSize }
                    }
                }
            }
        }
    }
}
