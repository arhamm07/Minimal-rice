pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Wayland

// Keep the old picture over swaybg during a change, behind all desktop windows.
PanelWindow {
    id: cover
    required property var previous
    required property real strength
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "minimal-wallpaper-transition"
    WlrLayershell.layer: WlrLayer.Bottom
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}
    color: "transparent"
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: cover.strength
        visible: picture.status === Image.Ready
        Image {
            id: picture
            anchors.fill: parent
            asynchronous: true
            cache: false
            source: cover.previous?.url ?? ""
            sourceSize.width: cover.previous?.mode === "center" ? 0 : cover.screen?.width ?? 1920
            fillMode: cover.previous?.mode === "fit" ? Image.PreserveAspectFit
                : cover.previous?.mode === "center" ? Image.Pad
                : cover.previous?.mode === "stretch" ? Image.Stretch : Image.PreserveAspectCrop
        }
    }
}
