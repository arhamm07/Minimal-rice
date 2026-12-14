pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Hyprland

PanelWindow {
    id: bar
    required property var services
    readonly property var monitor: Hyprland.monitorFor(screen)

    anchors { top: true; left: true; right: true }
    implicitHeight: 28
    exclusiveZone: 28
    color: "#17191c"

    component Label: Text {
        color: "#c7ccd1"
        font.family: "Noto Sans Mono"
        font.pixelSize: 12
        renderType: Text.NativeRendering
    }

    Row {
        anchors.left: parent.left
        anchors.leftMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        spacing: 3
        Repeater {
            model: Hyprland.workspaces.values
                .filter(w => w.id > 0 && w.monitor === bar.monitor)
                .sort((a, b) => a.id - b.id)
            delegate: Rectangle {
                id: workspaceButton
                required property var modelData
                width: Math.min(96, Math.max(26, workspaceLabel.implicitWidth + 12))
                height: 22
                color: modelData.active ? "#303841" : "transparent"
                Label {
                    id: workspaceLabel
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, parent.width - 12)
                    elide: Text.ElideRight
                    text: workspaceButton.modelData.name
                    color: workspaceButton.modelData.urgent ? "#e6ac78" : "#c7ccd1"
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: bar.services.activateWorkspace(workspaceButton.modelData.id)
                }
            }
        }
    }

    // Keep clock independent of changing workspace/status text widths.
    Label {
        anchors.centerIn: parent
        text: bar.services.clockText
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: bar.services.openPopup("calendar", bar.screen)
        }
    }
    Row {
        anchors.right: parent.right
        anchors.rightMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        spacing: 16
        Label {
            text: bar.services.networkText
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: bar.services.openPopup("controls", bar.screen)
            }
        }
        Label {
            text: bar.services.volumeText
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: bar.services.toggleMute()
                onWheel: event => {
                    if (event.angleDelta.y !== 0)
                        bar.services.adjustVolume(event.angleDelta.y > 0 ? 0.05 : -0.05);
                    event.accepted = true;
                }
            }
        }
        Label {
            text: "PWR"
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: bar.services.openPopup("power", bar.screen)
            }
        }
        Label {
            visible: bar.services.batteryPresent
            text: bar.services.batteryText
            color: bar.services.battery && bar.services.battery.percentage <= 0.15 ? "#e6ac78" : "#c7ccd1"
        }
    }
}
