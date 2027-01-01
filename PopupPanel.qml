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
    readonly property var heading: ({
        clipboard: ["\uf0ea", "Clipboard"], clearClipboard: ["\uf0ea", "Clipboard"],
        switcher: ["\uf009", "Switch window"], overview: ["\uf00a", "Workspaces"],
        controls: ["\uf1de", "Control center"], stats: ["\uf2db", "App usage"],
        uv: ["\uf121", "uv commands"],
        shortcuts: ["\uf11c", "Keyboard shortcuts"], planner: ["\uf046", "Daily tasks"],
        calendar: ["\uf073", "Calendar"], wallpaper: ["\uf03e", "Wallpapers"],
        wifi: ["\uf1eb", "Wi-Fi networks"], bluetooth: ["\uf293", "Bluetooth"],
        volume: ["\uf028", "Audio"], battery: ["\uf240", "Battery"]
    })[mode] ?? ["", ""]
    readonly property bool contentLoaded: content.status === Loader.Ready
    readonly property var details: !content.item ? ({}) : mode === "controls" ? content.item.diagnostics
        : mode === "power" ? ({pendingAction: content.item.pendingAction})
        : mode === "calendar" ? ({monthOffset: content.item.monthOffset, month: Qt.formatDateTime(content.item.month, "yyyy-MM")})
        : ["clipboard", "clearClipboard", "overview", "switcher", "uv", "shortcuts", "stats", "wallpaper", "bluetooth", "wifi"].includes(mode) ? content.item.diagnostics : ({})
    readonly property bool clipboardPage: mode === "clipboard" || mode === "clearClipboard"
    readonly property bool windowPage: mode === "overview" || mode === "switcher"
    function stepWindow(delta: int): void { if (windowPage && content.item) content.item.step(delta) }
    function acceptWindow(): void { if (windowPage && content.item) content.item.accept() }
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
    readonly property bool nestedDevice: devicePage && controlsHeight > 0
    readonly property bool onLeft: mode === "controls" || mode === "stats" || nestedDevice
    anchors { top: !panel.windowPage; left: panel.onLeft; right: !panel.windowPage && !panel.onLeft && panel.mode !== "calendar" }
    margins { left: Theme.barGap; top: panel.windowPage ? 0 : Theme.barGap + Theme.barHeight + 6; right: Theme.barGap }
    property int controlsHeight: 0
    readonly property bool devicePage: mode === "wifi" || mode === "bluetooth"
    readonly property int inset: mode === "power" ? 9 : 16
    implicitWidth: Math.min(clipboardPage ? 490 : windowPage ? 540 : mode === "uv" ? 560 : mode === "shortcuts" ? 520 : mode === "wallpaper" ? 560 : mode === "power" ? 264 : 400, screen ? screen.width - 16 : 400)
    implicitHeight: Math.min(controlsHeight || (devicePage ? 444 : body.implicitHeight + 2 * inset), screen ? screen.height - 58 : 650)
    WlrLayershell.namespace: "minimal-popup"
    exclusionMode: ExclusionMode.Ignore
    focusable: true
    color: "transparent"
    visible: true
    Rectangle { anchors.fill: parent; color: Theme.background; radius:10; border.width: 1; border.color: Theme.border }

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
                spacing: 10
                Text {
                    Layout.preferredWidth: 20
                    horizontalAlignment: Text.AlignHCenter
                    text: panel.heading[0]
                    color: Theme.accent
                    font { family: Theme.iconFont; pixelSize: 17 }
                }
                Text {
                    id: title
                    Layout.fillWidth: true
                    text: panel.heading[1]
                    elide: Text.ElideRight
                    color: Theme.text
                    font { family: Theme.font; pixelSize: Theme.headingSize; weight: Font.DemiBold }
                }
                // Draw only when the header has room. No animation or wallpaper reads.
                Canvas {
                    Layout.preferredWidth: 114
                    Layout.preferredHeight: 26
                    visible: viewport.width > title.implicitWidth + 210
                    readonly property color ink: Theme.accent
                    onInkChanged: requestPaint()
                    onPaint: {
                        const pen = getContext("2d")
                        pen.clearRect(0, 0, width, height)
                        pen.fillStyle = ink
                        pen.globalAlpha = 0.21
                        pen.beginPath()
                        pen.moveTo(0, 24)
                        for (const [x,y] of [[17,19],[24,20],[43,11],[50,14],[69,3],[80,10],[87,9],[106,20],[114,24]])
                            pen.lineTo(x, y)
                        pen.fill()
                        pen.globalAlpha = 0.55
                        pen.beginPath()
                        pen.moveTo(20,24)
                        for (const [x,y] of [[45,18],[54,19],[69,11],[73,13],[79,12],[98,22],[114,24]])
                            pen.lineTo(x,y)
                        pen.fill()
                        for (const x of [88,96,104]) {
                            const top = x === 96 ? 6 : 12
                            pen.beginPath()
                            pen.moveTo(x,top)
                            pen.lineTo(x-5,24)
                            pen.lineTo(x+5,24)
                            pen.fill()
                        }
                    }
                }
                FlatButton { text: "\uf00d"; Accessible.name: "Close"; padding: 3; implicitWidth: 28; implicitHeight: 28; onClicked: panel.services.closePopup() }
            }
            Rectangle {
                visible: panel.mode !== "power"
                Layout.fillWidth: true
                implicitHeight: 1
                color: Theme.border
                Rectangle { width: 20; height: 1; color: Theme.accent }
            }
            Loader {
                id: content
                Layout.fillHeight: panel.devicePage
                onLoaded: viewport.contentY = 0
                focus: panel.mode === "uv" || panel.clipboardPage || panel.windowPage || panel.mode === "wallpaper" || panel.mode === "shortcuts" || panel.mode === "power" || panel.mode === "planner"
                Layout.fillWidth: true
                sourceComponent: panel.clipboardPage ? historyPage : panel.windowPage ? windowsPage : panel.mode === "uv" ? uvPage : panel.mode === "shortcuts" ? shortcutsPage : panel.mode === "planner" ? plannerPage : panel.mode === "stats" ? statsPage : panel.mode === "volume" ? volumePage : panel.mode === "battery" ? batteryPage : panel.mode === "controls" ? controls : panel.mode === "calendar" ? calendar : panel.mode === "wallpaper" ? wallpaper : panel.mode === "bluetooth" ? bluetooth : panel.mode === "wifi" ? wifi : power
            }
        }
        }
    }
    Component { id: historyPage; ClipboardView { services: panel.services; confirmClear: panel.mode === "clearClipboard" } }
    Component { id: windowsPage; WindowView { services: panel.services; overview: panel.mode === "overview" } }
    Component { id: uvPage; UvView {} }
    Component { id: shortcutsPage; ShortcutView {} }
    Component { id: statsPage; StatsView { services: panel.services } }
    Component { id: volumePage; VolumeControls { services: panel.services; expanded: true } }
    Component { id: batteryPage; BatteryView { services: panel.services } }
    Component { id: controls; QuickControls { services: panel.services } }
    Component { id: plannerPage; PlannerView { planner: panel.services.planner; onEditorRequested: viewport.contentY = 0 } }
    Component { id: calendar; CalendarView { planner: panel.services.planner } }
    Component { id: power; PowerMenu { services: panel.services } }
    Component { id: wallpaper; WallpaperPicker { services: panel.services } }
    Component { id: bluetooth; BluetoothView { services: panel.services; nested: panel.nestedDevice } }
    Component { id: wifi; WifiView { services: panel.services; nested: panel.nestedDevice } }
}
