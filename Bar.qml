pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Bluetooth

PanelWindow {
    id: bar
    required property var services
    readonly property var monitor: Hyprland.monitorFor(screen)
    anchors { top: true; left: true; right: true }
    margins { top: Theme.barGap; left: Theme.barGap; right: Theme.barGap }
    implicitHeight: Theme.barHeight
    exclusiveZone: Theme.barHeight + Theme.barGap
    color: "transparent"

    // Keep a single layer surface. Only the painted groups accept input.
    mask: Region {
        Region { item: leftPlate; radius: leftPlate.radius }
        Region { item: clockPlate; radius: clockPlate.radius }
        Region { item: rightPlate; radius: rightPlate.radius }
    }
    Rectangle {
        id: leftPlate
        height: bar.height
        color: Theme.background
        width: Theme.splitBar ? Math.ceil(leftGroup.width) + 12 : bar.width
        radius: Theme.splitBar ? 7 : 8
        border.width: Theme.splitBar ? 0 : 1
        border.color: Theme.border
    }
    Rectangle {
        id: clockPlate
        height: bar.height
        color: Theme.background
        radius: 5
        anchors.horizontalCenter: parent.horizontalCenter
        width: Theme.splitBar ? Math.ceil(clock.width) + 14 : 0
    }
    Rectangle {
        id: rightPlate
        height: bar.height
        color: Theme.background
        radius: 5
        anchors.right: parent.right
        width: Theme.splitBar ? Math.ceil(rightGroup.width) + 12 : 0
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
        property bool dot: false
        property color textColor: Theme.text
        property bool selected: false
        property bool separateHighlight: false
        readonly property color foreground: !selected ? (hit.containsMouse ? Theme.accent : textColor)
            : Theme.splitBar && separateHighlight ? "#000000" : Theme.accent
        property int labelColumns: 0
        signal clicked(int button)
        signal scrolled(int direction)
        width: Math.max(Theme.splitBar ? 26 : 28, content.implicitWidth + 14)
        height: 24
        radius: 6
        color: selected ? (separateHighlight ? "transparent" : Theme.selected) : hit.containsMouse ? Theme.selected : "transparent"
        Row {
            id: content
            anchors.centerIn: parent
            spacing: (button.dot || glyph.visible) && label.visible ? 6 : 0
            Rectangle {
                visible: button.dot
                anchors.verticalCenter: parent.verticalCenter
                width: 7; height: 7; radius: 4
                color: Theme.accent
            }
            Text {
                id: glyph
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                color: button.foreground
                font { family: Theme.iconFont; pixelSize: Theme.iconSize }
                renderType: Text.NativeRendering
            }
            Text {
                id: label
                width: button.labelColumns ? Math.ceil(metrics.advanceWidth("0") * button.labelColumns) : implicitWidth
                horizontalAlignment: Text.AlignRight
                visible: text !== ""
                anchors.verticalCenter: parent.verticalCenter
                color: button.foreground
                font { family: Theme.font; pixelSize: Theme.fontSize; weight: button.separateHighlight && button.selected ? Font.Bold : Font.Normal }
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
        id: leftGroup
        anchors { left: parent.left; leftMargin: Theme.splitBar ? 6 : 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        Item {
            id: workspaceStrip
            width: workspaceRow.implicitWidth
            height: 24
            readonly property var current: workspaceRow.children.find(item => item.selected === true)
            Rectangle {
                visible: !!workspaceStrip.current
                objectName: "workspaceMarker"
                x: (workspaceStrip.current?.x ?? 0) + (slotWidth - width) / 2
                readonly property real slotWidth: workspaceStrip.current?.width ?? 0
                width: Theme.splitBar && slotWidth <= 30 ? height : slotWidth
                height: parent.height - 2
                anchors.verticalCenter: parent.verticalCenter
                radius: Theme.splitBar ? height / 2 : 6
                color: Theme.splitBar ? Theme.accent : Theme.selected
                Behavior on x {
                    NumberAnimation { duration: 145; easing.type: Easing.OutCubic }
                }
            }
            Row {
                id: workspaceRow
                spacing: Theme.splitBar ? 2 : 4
                Repeater {
                    model: Hyprland.workspaces.values.filter(w => w.id > 0 && w.monitor === bar.monitor).sort((a,b) => a.id-b.id)
                    delegate: BarButton {
                        required property var modelData
                        selected: modelData.active
                        separateHighlight: true
                        text: modelData.name.length > 8 ? modelData.name.slice(0,7) + "…" : modelData.name
                        textColor: modelData.urgent ? Theme.warning
                            : Theme.splitBar && modelData.toplevels.values.length > 0 ? Theme.text : Theme.muted
                        onClicked: {
                            if (modelData.active) bar.services.openPopup("controls", bar.screen);
                            else bar.services.activateWorkspace(modelData.id);
                        }
                    }
                }
            }
        }
        Rectangle { width: 1; height: 15; anchors.verticalCenter: parent.verticalCenter; color: Theme.border }
        BarButton {
            icon: "\uf2db"
            labelColumns: Theme.splitBar ? 4 : 8
            text: Theme.splitBar ? bar.services.systemStats.cpuText.slice(4).trim() : bar.services.systemStats.cpuText
            Accessible.name: bar.services.systemStats.cpuText
            selected: bar.services.popupMode === "stats" && bar.services.popupScreen === bar.screen && bar.services.usageSort === "cpu"
            onClicked: bar.services.openUsage("cpu", bar.screen)
            textColor: Theme.muted
        }
        BarButton {
            icon: "\uefc5"
            labelColumns: Theme.splitBar ? 5 : 9
            text: Theme.splitBar ? bar.services.systemStats.memoryText.slice(4).trim() : bar.services.systemStats.memoryText
            Accessible.name: bar.services.systemStats.memoryText
            selected: bar.services.popupMode === "stats" && bar.services.popupScreen === bar.screen && bar.services.usageSort === "ram"
            onClicked: bar.services.openUsage("ram", bar.screen)
            textColor: Theme.muted
        }
    }
    BarButton {
        id: clock
        dot: Theme.splitBar
        anchors.centerIn: parent
        icon: Theme.splitBar ? "" : "\uf017"
        text: bar.services.clockText
        selected: bar.services.popupMode === "calendar" && bar.services.popupScreen === bar.screen
        onClicked: bar.services.openPopup("calendar", bar.screen)
    }
    Row {
        id: rightGroup
        anchors { right: parent.right; rightMargin: Theme.splitBar ? 6 : 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        BarButton {
            text: "uv"
            Accessible.name: "uv commands"
            selected: bar.services.popupMode === "uv" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("uv", bar.screen)
        }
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
            text: Theme.splitBar && ["Wi-Fi", "LAN"].includes(bar.services.networkText) ? "" : bar.services.networkText
            Accessible.name: bar.services.networkText
            selected: bar.services.popupMode === "wifi" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("wifi", bar.screen)
        }
        BarButton {
            icon: "\uf293"
            Accessible.name: "Bluetooth"
            textColor: Bluetooth.defaultAdapter?.enabled ? Theme.text : Theme.muted
            selected: bar.services.popupMode === "bluetooth" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("bluetooth", bar.screen)
        }
        BarButton {
            icon: bar.services.audio && bar.services.audio.muted ? "\uf026" : "\uf028"
            text: bar.services.volumeText.replace("VOL ", "")
            Accessible.name: "Volume"
            selected: bar.services.popupMode === "volume" && bar.services.popupScreen === bar.screen
            onClicked: button => {
                if (button === Qt.RightButton) bar.services.toggleMute();
                else bar.services.openPopup("volume", bar.screen);
            }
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
            Accessible.name: "Battery"
            selected: bar.services.popupMode === "battery" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("battery", bar.screen)
        }
        Rectangle { width: 1; height: 15; anchors.verticalCenter: parent.verticalCenter; color: Theme.border }
        BarButton {
            icon: "\uf011"
            selected: bar.services.popupMode === "power" && bar.services.popupScreen === bar.screen
            onClicked: bar.services.openPopup("power", bar.screen)
        }
    }
}
