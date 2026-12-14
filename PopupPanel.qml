pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland
import "Theme.js" as Theme

PanelWindow {
    id: panel
    required property var services
    required property string mode
    readonly property bool contentLoaded: content.status === Loader.Ready
    readonly property var details: !content.item ? ({}) : mode === "controls" ? content.item.diagnostics
        : mode === "power" ? ({pendingAction: content.item.pendingAction})
        : mode === "calendar" ? ({monthOffset: content.item.monthOffset, month: Qt.formatDateTime(content.item.month, "yyyy-MM")})
        : ["wallpaper", "bluetooth", "wifi"].includes(mode) ? content.item.diagnostics : ({})
    function scanWifi(): bool { return mode === "wifi" && content.item ? content.item.startScan() : false; }
    function scanBluetooth(): bool { return mode === "bluetooth" && content.item ? content.item.startScan() : false; }
    function requestPower(action: string): bool {
        return mode === "power" && content.item ? content.item.request(action) : false;
    }
    function cancelPower(): void { if (mode === "power" && content.item) content.item.cancel(); }
    function changeMonth(delta: int): void { if (mode === "calendar" && content.item) content.item.monthOffset += delta; }
    function selectWallpaper(index: int): bool { return mode === "wallpaper" && content.item ? content.item.selectIndex(index) : false; }
    function searchWallpapers(value: string): void { if (mode === "wallpaper" && content.item) content.item.setSearch(value); }
    function applyWallpaper(): bool { return mode === "wallpaper" && content.item ? content.item.applySelection() : false; }
    anchors { top: true; right: true }
    margins { top: Theme.barGap + Theme.barHeight + 6; right: Theme.barGap }
    implicitWidth: Math.min(mode === "wallpaper" ? 560 : ["bluetooth","wifi"].includes(mode) ? 480 : mode === "power" ? 420 : 400, screen ? screen.width - 16 : 400)
    implicitHeight: Math.min(body.implicitHeight + 32, screen ? screen.height - 58 : 650)
    exclusionMode: ExclusionMode.Ignore
    focusable: true
    color: "transparent"
    visible: true
    Rectangle { anchors.fill: parent; color: Theme.background; radius:12; border.width: 1; border.color: Theme.border }

    HyprlandFocusGrab {
        windows: [panel]
        active: panel.visible
        onCleared: panel.services.closePopup()
    }
    FocusScope {
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: panel.services.closePopup()
        Flickable {
            id: viewport
            anchors { fill: parent; margins: 16 }
            contentWidth: width
            contentHeight: body.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: body
            width: viewport.width
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: panel.mode === "controls" ? "Control center" : panel.mode === "calendar" ? "Calendar" : panel.mode === "wallpaper" ? "Wallpapers" : panel.mode === "bluetooth" ? "Bluetooth" : panel.mode === "wifi" ? "Wi-Fi networks" : "Your session"
                    color: Theme.accent
                    font { family: Theme.font; pixelSize: 14 }
                }
                FlatButton { text: "×"; implicitWidth:30; onClicked: panel.services.closePopup() }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
            Loader {
                id: content
                Layout.fillWidth: true
                sourceComponent: panel.mode === "controls" ? controls : panel.mode === "calendar" ? calendar : panel.mode === "wallpaper" ? wallpaper : panel.mode === "bluetooth" ? bluetooth : panel.mode === "wifi" ? wifi : power
            }
        }
        }
    }
    Component { id: controls; QuickControls { services: panel.services } }
    Component { id: calendar; CalendarView {} }
    Component { id: power; PowerMenu { services: panel.services } }
    Component { id: wallpaper; WallpaperPicker { services: panel.services } }
    Component { id: bluetooth; BluetoothView { services: panel.services } }
    Component { id: wifi; WifiView { services: panel.services } }
}
