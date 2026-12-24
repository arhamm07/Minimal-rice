pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

PanelWindow {
    id: bar
    required property var services
    readonly property var monitor: Hyprland.monitorFor(screen)
    anchors { top: true; left: true; right: true }
    margins { top: Theme.barGap; left: Theme.barGap; right: Theme.barGap }
    implicitHeight: Theme.barHeight
    exclusiveZone: Theme.barHeight + Theme.barGap
    // Only the rounded corner cutouts are transparent. The bar itself is opaque.
    color: "transparent"

    Rectangle {
        anchors.fill: parent
        radius: 8
        color: Theme.background
        border.width: 1
        border.color: Theme.border
    }

    // Keep the inhibitor on a persistent surface when the controls close.
    IdleInhibitor {
        window: bar
        enabled: bar.services.caffeineEnabled
    }

    FontMetrics {
        id: metrics
        font { family: Theme.font; pixelSize: Theme.fontSize }
    }
    component BarButton: Rectangle {
        id: button
        property alias text: label.text
        property alias icon: glyph.text
        property color textColor: Theme.text
        property bool selected: false
        property bool separateHighlight: false
        property int labelColumns: 0
        signal clicked(int button)
        signal scrolled(int direction)
        width: Math.max(28, content.implicitWidth + 14)
        height: 24
        radius: 4
        color: selected ? (separateHighlight ? "transparent" : Theme.selected) : hit.containsMouse ? Theme.hover : "transparent"
        Row {
            id: content
            anchors.centerIn: parent
            spacing: glyph.visible && label.visible ? 6 : 0
            Text {
                id: glyph
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                color: button.selected ? Theme.accent : button.textColor
                font { family: Theme.iconFont; pixelSize: Theme.iconSize }
                renderType: Text.NativeRendering
            }
            Text {
                id: label
                width: button.labelColumns ? Math.ceil(metrics.advanceWidth("0") * button.labelColumns) : implicitWidth
                horizontalAlignment: Text.AlignRight
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                color: button.selected ? Theme.accent : button.textColor
                font { family: Theme.font; pixelSize: Theme.fontSize }
                renderType: Text.NativeRendering
            }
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

    Row {
        anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        Item {
            id: workspaceStrip
            width: workspaceRow.implicitWidth
            height: 24
            readonly property var current: workspaceRow.children.find(item => item.selected === true)
            Rectangle {
                visible: !!workspaceStrip.current
                x: workspaceStrip.current?.x ?? 0
                width: workspaceStrip.current?.width ?? 0
                height: parent.height
                radius: 4
                color: Theme.selected
                Behavior on x {
                    NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
                }
            }
            Row {
                id: workspaceRow
                spacing: 4
                Repeater {
                    model: Hyprland.workspaces.values.filter(w => w.id > 0 && w.monitor === bar.monitor).sort((a,b) => a.id-b.id)
                    delegate: BarButton {
                        required property var modelData
                        selected: modelData.active
                        separateHighlight: true
                        text: modelData.name.length > 8 ? modelData.name.slice(0,7) + "…" : modelData.name
                        textColor: modelData.urgent ? Theme.warning : Theme.muted
                        onClicked: bar.services.activateWorkspace(modelData.id)
                    }
                }
            }
        }
        Rectangle { width: 1; height: 12; anchors.verticalCenter: parent.verticalCenter; color: Theme.border }
        BarButton {
            icon: "\uf2db"
            labelColumns: 8
            text: bar.services.systemStats.cpuText
            selected: bar.services.popupMode === "stats" && bar.services.popupScreen === bar.screen && bar.services.usageSort === "cpu"
            onClicked: bar.services.openUsage("cpu", bar.screen)
            textColor: Theme.muted
        }
        BarButton {
            icon: "\uefc5"
            labelColumns: 9
            text: bar.services.systemStats.memoryText
            selected: bar.services.popupMode === "stats" && bar.services.popupScreen === bar.screen && bar.services.usageSort === "ram"
            onClicked: bar.services.openUsage("ram", bar.screen)
            textColor: Theme.muted
        }
    }
    BarButton {
        anchors.centerIn: parent
        icon: "\uf017"
        text: bar.services.clockText
        selected: bar.services.popupMode === "calendar" && bar.services.popupScreen === bar.screen
        onClicked: bar.services.openPopup("calendar", bar.screen)
    }
    Row {
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        BarButton {
            readonly property var planner: bar.services.planner
            icon: "\uf0ae"
            text: planner.error ? "!" : planner.tasks.length ? planner.completed + "/" + planner.tasks.length : ""
            selected: bar.services.popupMode === "planner" && bar.services.popupScreen === bar.screen
            Accessible.name: "Daily tasks " + text
            onClicked: bar.services.openPopup("planner", bar.screen)
        }
        BarButton {
            visible: bar.services.caffeineEnabled
            icon: "\uf0f4"
            selected: true
            Accessible.name: "Caffeine on. Click to resume idle locking and screen timeout."
            onClicked: button => {
                if (button === Qt.LeftButton) bar.services.caffeineEnabled = false;
            }
        }
        BarButton {
            icon: "\uf0f3"
            text: bar.services.notificationService.doNotDisturb ? "DND"
                : bar.services.notificationService.fullscreenQuiet ? "Auto"
                : bar.services.notificationService.items.length > 0 ? String(bar.services.notificationService.items.length) : ""
            selected: bar.services.notificationService.quiet
            onClicked: button => {
                if (button === Qt.RightButton) bar.services.notificationService.dismissAll();
                else bar.services.notificationService.toggleDnd();
            }
        }
        BarButton {
            icon: bar.services.networkText === "Wi-Fi" ? "\uf1eb" : bar.services.networkText === "LAN" ? "\uf0e8" : "\uf127"
            text: bar.services.networkText
            selected: bar.services.popupMode === "controls" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("controls", bar.screen)
        }
        BarButton {
            icon: bar.services.audio && bar.services.audio.muted ? "\uf026" : "\uf028"
            text: bar.services.volumeText.replace("VOL ", "")
            onClicked: button => { if (button === Qt.RightButton) bar.services.openPopup("controls", bar.screen); else bar.services.toggleMute(); }
            onScrolled: direction => bar.services.adjustVolume(direction * 0.05)
        }
        BarButton {
            visible: bar.services.batteryPresent
            icon: bar.services.battery ? (bar.services.battery.percentage <= 0.15 ? "\uf244"
                : bar.services.battery.percentage <= 0.35 ? "\uf243"
                : bar.services.battery.percentage <= 0.65 ? "\uf242"
                : bar.services.battery.percentage <= 0.85 ? "\uf241" : "\uf240") : "\uf244"
            text: bar.services.batteryText.replace("BAT ", "")
            textColor: bar.services.battery && bar.services.battery.percentage <= 0.15 ? Theme.warning : Theme.muted
            onClicked: bar.services.openPopup("controls", bar.screen)
        }
        Rectangle { width: 1; height: 12; anchors.verticalCenter: parent.verticalCenter; color: Theme.border }
        BarButton {
            icon: "\uf011"
            selected: bar.services.popupMode === "power" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("power", bar.screen)
        }
    }
}
