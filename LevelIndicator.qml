pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Wayland
import "Theme.js" as Theme

PanelWindow {
    id: indicator
    required property string label
    required property int level
    anchors { bottom: true }
    margins { bottom: 60 }
    implicitWidth: 260
    implicitHeight: 58
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "minimal-level"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}
    color: "transparent"

    Rectangle {
        anchors.fill: parent
        radius: 10
        color: Theme.background
        border.color: Theme.border
        Text {
            anchors { left: parent.left; top: parent.top; margins: 14 }
            text: indicator.label
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        Text {
            anchors { right: parent.right; top: parent.top; margins: 14 }
            text: indicator.level + "%"
            color: Theme.accent
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 14 }
            height: 5
            color: Theme.border
            radius: 3
            Rectangle {
                width: parent.width * Math.min(100, indicator.level) / 100
                height: parent.height
                radius: 3
                color: Theme.accent
            }
        }
    }
}
