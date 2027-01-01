pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: indicator
    required property string label
    required property int level
    readonly property int tickCount: track.tickCount
    readonly property int filledTicks: track.filledTicks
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
        TickTrack {
            id: track
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 14 }
            height: tickHeight
            position: indicator.level / 100
        }
    }
}
