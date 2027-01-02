pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Networking
import Quickshell.Bluetooth
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower

ShellRoot {
    id: root
    // Let an in-flight apply finish even when the picker is dismissed.
    readonly property string wallpaperHelper: Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/wallpaper.py"
    readonly property bool applyingWallpaper: wallpaperProcess.running
    signal wallpaperResult(var result)
    property var wallpaperCover: null
    property real coverStrength: 1
    Variants {
        model: root.wallpaperCover ? Quickshell.screens : []
        WallpaperCover {
            required property var modelData
            screen: modelData
            previous: root.wallpaperCover
            strength: root.coverStrength
        }
    }
    NumberAnimation {
        id: reveal
        target: root
        property: "coverStrength"
        from: 1
        to: 0
        duration: 240
        easing.type: Easing.InOutQuad
        onFinished: root.wallpaperCover = null
    }
    function changeWallpaper(args: var, previous: var): void {
        if (applyingWallpaper) return
        reveal.stop()
        coverStrength = 1
        wallpaperCover = previous
        wallpaperProcess.command = ["python3", wallpaperHelper, ...args]
        wallpaperProcess.running = true
    }
    function undoWallpaper(previous: var): void {
        changeWallpaper(["undo"], previous)
    }
    function setWallpaper(path: string, fit: string, theme: string, previous: var): void {
        changeWallpaper(["apply", path, "--mode", fit, "--theme", theme], previous)
    }
    Process {
        id: wallpaperProcess
        onExited: if (root.wallpaperCover) reveal.restart()
        stdout: StdioCollector {
            onStreamFinished: {
                let result
                try { result = JSON.parse(text) }
                catch (_) { result = {error: "Wallpaper helper returned an unexpected response."} }
                root.wallpaperResult(result)
                if (result.error && root.popupMode !== "wallpaper")
                    Quickshell.execDetached(["notify-send", "--", "Wallpaper", result.error])
            }
        }
    }
    BluetoothPower { id: btPower; adapter: Bluetooth.defaultAdapter }
    readonly property var bluetoothPower: btPower
    Notifications { id: notifications }
    readonly property var notificationService: notifications
    readonly property var planner: checklist
    Planner {
        id: checklist
        now: clock.date
        onReminder: title => Quickshell.execDetached(["notify-send", "-a", "Daily tasks", "--", title])
    }
    SystemStats { id: stats }
    readonly property var systemStats: stats

    // Shared across monitors, reset on shell restart.
    property bool caffeineEnabled: false
    // Display-only cache survives closing the controls, never used for DDC writes.
    property var monitorBrightness: ({})
    property string usageSort: "cpu"
    function openUsage(key: string, targetScreen: var): void {
        const switchColumn = popupMode === "stats" && popupScreen === targetScreen && usageSort !== key;
        usageSort = key;
        if (!switchColumn) openPopup("stats", targetScreen);
    }
    // Keep only compositor addresses. Titles and icons are resolved while the panel is open.
    property var recentWindows: []
    property int switchDirection: 1
    function rememberActive(): void {
        const address = Hyprland.activeToplevel?.address
        if (address) recentWindows = [address, ...recentWindows.filter(a => a !== address)].slice(0, 128)
    }
    Connections {
        target: Hyprland
        function onActiveToplevelChanged(): void { root.rememberActive() }
    }
    Component.onCompleted: rememberActive()
    function cycleWindows(delta: int): void {
        if (popupMode === "switcher") {
            if (popup.item) popup.item.stepWindow(delta)
            return
        }
        switchDirection = delta
        const screen = Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused)
        openPopup("switcher", screen || Quickshell.screens[0])
    }
    function finishSwitch(): void {
        if (popupMode === "switcher" && popup.item) popup.item.acceptWindow()
    }
    GlobalShortcut { appid: "minimal"; name: "next"; onPressed: root.cycleWindows(1) }
    GlobalShortcut { appid: "minimal"; name: "previous"; onPressed: root.cycleWindows(-1) }
    GlobalShortcut {
        appid: "minimal"; name: "choose"
        onPressed: root.finishSwitch()
        onReleased: root.finishSwitch()
    }
    property string popupMode: ""
    property var popupScreen: null
    readonly property bool popupLoaded: popup.active
    function openPopup(mode: string, targetScreen: var): bool {
        if (!["controls", "volume", "battery", "calendar", "power", "wallpaper", "bluetooth", "wifi", "stats", "planner", "uv", "shortcuts", "overview", "switcher", "clipboard", "clearClipboard"].includes(mode)) return false;
        if (popupMode === mode && popupScreen === targetScreen) { closePopup(); return true; }
        const destination = targetScreen || Quickshell.screens[0];
        popupMode = "";
        popupScreen = destination;
        popupMode = mode;
        return true;
    }
    function openDevicePage(mode: string): bool {
        const panel = popup.item as PopupPanel;
        if (!panel) return false;
        if (popupMode === "controls" && (mode === "wifi" || mode === "bluetooth"))
            panel.controlsHeight = panel.height;
        else if (!(panel.nestedDevice && mode === "controls"))
            return false;
        // Preserve the layer and its geometry for in-place navigation.
        popupMode = mode;
        return true;
    }
    function closePopup(): void { popupMode = ""; }
    LazyLoader {
        id: popup
        active: root.popupMode !== "" && root.popupScreen !== null
        PopupPanel { services: root; mode: root.popupMode; screen: root.popupScreen }
    }

    Connections {
        target: Quickshell
        function onScreensChanged(): void {
            for (const name of Object.keys(root.monitorBrightness)) {
                if (!Quickshell.screens.some(s => s.name === name))
                    delete root.monitorBrightness[name];
            }
            if (root.popupScreen && !Quickshell.screens.includes(root.popupScreen)) {
                root.closePopup();
                root.popupScreen = null;
            }
        }
    }

    // Shared services live once, not once per monitor.
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var audio: sink && sink.ready ? sink.audio : null
    readonly property var battery: UPower.displayDevice
    readonly property bool batteryPresent: !!battery && battery.ready && battery.isPresent
    readonly property string batteryText: batteryPresent
        ? "BAT " + Math.round(battery.percentage * 100) + "%"
          + (!UPower.onBattery ? " AC" : "")
        : ""
    readonly property string volumeText: !audio ? "VOL --"
        : audio.muted ? "MUTE" : "VOL " + Math.round(audio.volume * 100) + "%"
    // Use existing PipeWire updates. Ignore initial connection and sink switches.
    property var lastAudio: null
    onVolumeTextChanged: {
        if (audio && audio === lastAudio)
            showLevel(audio.muted ? "Muted" : "Volume", audio.muted ? 0 : Math.round(audio.volume * 100));
        lastAudio = audio;
    }
    property string levelLabel: ""
    property int levelValue: 0
    property var levelScreen: null
    function showLevel(label: string, value: int): void {
        if (value < 0 || !Quickshell.screens.length) return;
        levelScreen = Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused) || Quickshell.screens[0];
        levelLabel = label;
        levelValue = value;
        levelVisible = true;
        levelTimeout.restart();
    }
    property bool levelVisible: false
    Timer { id: levelTimeout; interval: 1000; onTriggered: root.levelVisible = false }
    LazyLoader {
        active: root.levelVisible && !!root.levelScreen
        LevelIndicator {
            screen: root.levelScreen
            label: root.levelLabel
            level: root.levelValue
        }
    }
    readonly property string clockText: Qt.formatDateTime(clock.date, "ddd h:mm AP")
    readonly property var connectedDevices: Networking.devices.values.filter(d => d.connected)
    readonly property string networkText: {
        if (Networking.backend === NetworkBackendType.None) return "NET --";
        const wired = connectedDevices.find(d => d.type === DeviceType.Wired);
        if (wired) return "LAN";
        const wifi = connectedDevices.find(d => d.type === DeviceType.Wifi);
        if (wifi) return "Wi-Fi";
        return "OFFLINE";
    }

    SystemClock { id: clock; precision: SystemClock.Minutes }
    PwObjectTracker { objects: root.sink ? [root.sink] : [] }

    function toggleMute(): void {
        if (root.audio) root.audio.muted = !root.audio.muted;
    }
    function adjustVolume(delta: real): void {
        if (root.audio) root.audio.volume = Math.max(0, Math.min(1, root.audio.volume + delta));
    }

    function activateWorkspace(id: int): bool {
        const workspace = Hyprland.workspaces.values.find(w => w.id === id);
        if (!workspace) return false;
        workspace.activate();
        return true;
    }

    // Local IPC shares the exact actions used by the visible bar.
    IpcHandler {
        target: "bar"
        function openPopup(mode: string): bool {
            const focused = Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused);
            return root.openPopup(mode, focused || Quickshell.screens[0]);
        }
        function openDevicePage(mode: string): bool { return root.openDevicePage(mode); }
        function closePopup(): void { root.closePopup(); }
        function scanBluetooth(): bool { return popup.item ? popup.item.scanBluetooth() : false; }
        function scanWifi(): bool { return popup.item ? popup.item.scanWifi() : false; }
        function requestPower(action: string): bool { return popup.item ? popup.item.requestPower(action) : false; }
        function cancelPower(): void { if (popup.item) popup.item.cancelPower(); }
        function changeMonth(delta: int): void { if (popup.item) popup.item.changeMonth(delta); }
        function selectWallpaper(index: int): bool { return popup.item ? popup.item.selectWallpaper(index) : false; }
        function searchWallpapers(value: string): void { if (popup.item) popup.item.searchWallpapers(value); }
        function applyWallpaper(): bool { return popup.item ? popup.item.applyWallpaper() : false; }
        function popupStatus(): string {
            return JSON.stringify({mode: root.popupMode, loaded: root.popupLoaded,
                contentLoaded: popup.item ? popup.item.contentLoaded : false,
                details: popup.item ? popup.item.details : {}});
        }
        function brightness(current: int, maximum: int): void {
            if (maximum > 0 && current >= 0 && current <= maximum)
                root.showLevel("Brightness", Math.round(100 * current / maximum));
        }
        function setCaffeine(enabled: bool): void { root.caffeineEnabled = enabled; }
        function toggleMute(): void { root.toggleMute(); }
        function adjustVolume(delta: real): void { root.adjustVolume(delta); }
        function activateWorkspace(id: int): bool { return root.activateWorkspace(id); }
        function status(): string {
            return JSON.stringify({
                accent: Theme.accent, background: Theme.background,
                caffeineEnabled: root.caffeineEnabled,
                clock: root.clockText,
                clockPrecision: clock.precision,
                cpuPercent: stats.cpuPercent,
                memoryUsedGiB: stats.memoryUsedGiB,
                memoryTotalGiB: stats.memoryTotalGiB,
                memoryPercent: stats.memoryPercent,
                statsSamples: stats.samples,
                battery: root.batteryText,
                batteryPresent: root.batteryPresent,
                volume: root.volumeText,
                network: root.networkText,
                networkConnectivity: NetworkConnectivity.toString(Networking.connectivity),
                wifiScanning: Networking.devices.values.filter(d => d.type === DeviceType.Wifi).map(d => d.scannerEnabled),
                workspaces: Hyprland.workspaces.values.map(w => ({id: w.id, name: w.name, active: w.active, focused: w.focused})),
                screens: Quickshell.screens.length
            });
        }
    }

    Variants {
        model: Quickshell.screens
        Bar {
            required property var modelData
            screen: modelData
            services: root
        }
    }
}
