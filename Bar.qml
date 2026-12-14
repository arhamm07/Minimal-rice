pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import "Theme.js" as Theme

PanelWindow {
    id: bar
    required property var services
    readonly property var monitor: Hyprland.monitorFor(screen)
    anchors { top: true; left: true; right: true }
    implicitHeight: 28
    exclusiveZone: 28
    color: Theme.background

    component BarButton: Rectangle {
        id: button
        property alias text: label.text
        property color textColor: Theme.text
        property bool selected: false
        signal clicked(int button)
        signal scrolled(int direction)
        width: Math.max(28, label.implicitWidth + 14)
        height: 22
        radius: 4
        color: selected ? Theme.selected : hit.containsMouse ? Theme.hover : "transparent"
        Text {
            id: label
            anchors.centerIn: parent
            color: button.selected ? Theme.accent : button.textColor
            font { family: Theme.font; pixelSize: Theme.fontSize }
            renderType: Text.NativeRendering
        }
        MouseArea {
            id: hit
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: event => button.clicked(event.button)
            onWheel: event => {
                if (event.angleDelta.y !== 0) button.scrolled(event.angleDelta.y > 0 ? 1 : -1);
                event.accepted = true;
            }
        }
    }
    Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 1; color: Theme.border }

    Row {
        anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        Repeater {
            model: Hyprland.workspaces.values.filter(w => w.id > 0 && w.monitor === bar.monitor).sort((a,b) => a.id-b.id)
            delegate: BarButton {
                required property var modelData
                text: modelData.name.length > 8 ? modelData.name.slice(0,7) + "…" : modelData.name
                selected: modelData.active
                textColor: modelData.urgent ? Theme.warning : Theme.muted
                onClicked: bar.services.activateWorkspace(modelData.id)
            }
        }
    }
    BarButton {
        anchors.centerIn: parent
        text: bar.services.clockText
        selected: bar.services.popupMode === "calendar" && bar.services.popupScreen === bar.screen
        onClicked: bar.services.openPopup("calendar", bar.screen)
    }
    Row {
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        BarButton {
            text: bar.services.networkText
            selected: bar.services.popupMode === "controls" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("controls", bar.screen)
        }
        BarButton {
            text: bar.services.volumeText
            onClicked: button => { if (button === Qt.RightButton) bar.services.openPopup("controls", bar.screen); else bar.services.toggleMute(); }
            onScrolled: direction => bar.services.adjustVolume(direction * 0.05)
        }
        BarButton {
            visible: bar.services.batteryPresent
            text: bar.services.batteryText
            textColor: bar.services.battery && bar.services.battery.percentage <= 0.15 ? Theme.warning : Theme.muted
            onClicked: bar.services.openPopup("controls", bar.screen)
        }
        Rectangle { width: 1; height: 12; anchors.verticalCenter: parent.verticalCenter; color: Theme.border }
        BarButton {
            text: "WALL"
            selected: bar.services.popupMode === "wallpaper" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("wallpaper", bar.screen)
        }
        BarButton {
            text: "PWR"
            selected: bar.services.popupMode === "power" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("power", bar.screen)
        }
    }
}
