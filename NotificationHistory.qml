pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import "Theme.js" as Theme

PanelWindow {
    id: panel
    required property var service
    property bool confirmClear: false
    anchors { top: true; right: true }
    margins { top: 48; right: 8 }
    implicitWidth: Math.min(420, screen ? screen.width - 16 : 420)
    implicitHeight: Math.min(560, screen ? screen.height - 64 : 560)
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "minimal-notification-history"
    focusable: true
    color: "transparent"
    Rectangle { anchors.fill: parent; color: Theme.background; radius: 10; border.color: Theme.border }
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
            Text { text: "Notification history"; color: Theme.accent; font { family: Theme.font; pixelSize: 15 } }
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
            Text { text: "Session only · last 100 · no saved actions"; color: Theme.muted; font { family: Theme.font; pixelSize: 11 } }
        }
        ListView {
            id: list
            anchors { top: heading.bottom; topMargin: 12; bottom: parent.bottom; left: parent.left; right: parent.right }
            clip: true
            spacing: 8
            model: panel.service.history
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
                height: contents.implicitHeight + 20
                radius: 6
                color: Theme.surface
                Column {
                    id: contents
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10 }
                    spacing: 6
                    Text {
                        width: parent.width
                        text: card.modelData.app + " · " + Qt.formatDateTime(card.modelData.time, "hh:mm")
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        color: Theme.accent
                        font { family: Theme.font; pixelSize: 11 }
                    }
                    Text {
                        width: parent.width
                        text: card.modelData.summary
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                        color: Theme.text
                        font { family: Theme.font; pixelSize: 13; bold: true }
                    }
                    Text {
                        width: parent.width
                        text: card.modelData.body
                        visible: text !== ""
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        maximumLineCount: 5
                        elide: Text.ElideRight
                        color: Theme.muted
                        font { family: Theme.font; pixelSize: 12 }
                    }
                }
            }
        }
    }
}
