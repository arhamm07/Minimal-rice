pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

PanelWindow {
    id: panel
    required property var services
    required property string mode
    readonly property bool contentLoaded: content.status === Loader.Ready
    readonly property var details: !content.item ? ({}) : mode === "controls" ? content.item.diagnostics
        : mode === "power" ? ({pendingAction: content.item.pendingAction})
        : mode === "calendar" ? ({monthOffset: content.item.monthOffset, month: Qt.formatDateTime(content.item.month, "yyyy-MM")})
        : ["shortcuts", "stats", "wallpaper", "bluetooth", "wifi"].includes(mode) ? content.item.diagnostics : ({})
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
    readonly property bool centered: mode === "controls" || (devicePage && controlsHeight > 0)
    anchors { top: !panel.centered; left: panel.mode === "stats"; right: !panel.centered && panel.mode !== "stats" && panel.mode !== "calendar" }
    margins { left: Theme.barGap; top: panel.centered ? 0 : Theme.barGap + Theme.barHeight + 6; right: Theme.barGap }
    property int controlsHeight: 0
    readonly property bool devicePage: mode === "wifi" || mode === "bluetooth"
    readonly property int inset: mode === "power" ? 9 : 14
    implicitWidth: Math.min(mode === "shortcuts" ? 470 : mode === "wallpaper" ? 560 : mode === "power" ? 264 : 400, screen ? screen.width - 16 : 400)
    implicitHeight: Math.min(controlsHeight || (devicePage ? 444 : body.implicitHeight + 2 * inset), screen ? screen.height - 58 : 650)
    WlrLayershell.namespace: "minimal-popup"
    exclusionMode: ExclusionMode.Ignore
    focusable: true
    color: "transparent"
    visible: true
    Rectangle { anchors.fill: parent; color: Theme.background; radius:8; border.width: 1; border.color: Theme.border }

    HyprlandFocusGrab {
        windows: [panel]
        active: panel.visible
        onCleared: panel.services.closePopup()
    }
    FocusScope {
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: {
            if (panel.mode === "power" && content.item?.pendingAction) panel.cancelPower();
            else panel.services.closePopup();
        }
        Flickable {
            id: viewport
            anchors { fill: parent; margins: panel.inset }
            contentWidth: width
            contentHeight: body.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: body
            width: viewport.width
            height: panel.devicePage ? Math.max(implicitHeight, viewport.height) : implicitHeight
            spacing: 10
            RowLayout {
                visible: panel.mode !== "power"
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: panel.mode === "shortcuts" ? "Keyboard shortcuts" : panel.mode === "planner" ? "Daily tasks" : panel.mode === "stats" ? "App usage" : panel.mode === "volume" ? "Audio" : panel.mode === "battery" ? "Battery" : panel.mode === "controls" ? "Control center" : panel.mode === "calendar" ? "Calendar" : panel.mode === "wallpaper" ? "Wallpapers" : panel.mode === "bluetooth" ? "Bluetooth" : panel.mode === "wifi" ? "Wi-Fi networks" : "Session"
                    color: Theme.accent
                    font { family: Theme.font; pixelSize: Theme.headingSize }
                }
                FlatButton { text: "×"; Accessible.name: "Close"; padding: 3; implicitWidth: 26; onClicked: panel.services.closePopup() }
            }
            Rectangle { visible: panel.mode !== "power"; Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
            Loader {
                id: content
                Layout.fillHeight: panel.devicePage
                onLoaded: viewport.contentY = 0
                focus: panel.mode === "shortcuts" || panel.mode === "power" || panel.mode === "planner"
                Layout.fillWidth: true
                sourceComponent: panel.mode === "shortcuts" ? shortcutsPage : panel.mode === "planner" ? plannerPage : panel.mode === "stats" ? statsPage : panel.mode === "volume" ? volumePage : panel.mode === "battery" ? batteryPage : panel.mode === "controls" ? controls : panel.mode === "calendar" ? calendar : panel.mode === "wallpaper" ? wallpaper : panel.mode === "bluetooth" ? bluetooth : panel.mode === "wifi" ? wifi : power
            }
        }
        }
    }
    Component { id: shortcutsPage; ShortcutView {} }
    Component { id: statsPage; StatsView { services: panel.services } }
    Component { id: volumePage; VolumeControls { services: panel.services } }
    Component { id: batteryPage; BatteryView { services: panel.services } }
    Component { id: controls; QuickControls { services: panel.services } }
    Component { id: plannerPage; PlannerView { planner: panel.services.planner; onEditorRequested: viewport.contentY = 0 } }
    Component { id: calendar; CalendarView { planner: panel.services.planner } }
    Component { id: power; PowerMenu { services: panel.services } }
    Component { id: wallpaper; WallpaperPicker { services: panel.services } }
    Component { id: bluetooth; BluetoothView { services: panel.services; nested: panel.centered } }
    Component { id: wifi; WifiView { services: panel.services; nested: panel.centered } }
}
