#!/bin/bash
# Render the real bar with a full set of controls and ten workspaces, outside the session.
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp Bar.qml LevelIndicator.qml Theme.qml TickTrack.qml BatteryView.qml VolumeControls.qml AudioChannel.qml FlatComboBox.qml FlatSlider.qml FlatButton.qml "$tmp/"
sed -i 's/model: Hyprland.workspaces.values.*/model: Array.from({length: 10}, (_, i) => ({id: i + 1, name: String(i + 1), active: i === 2, urgent: false, toplevels: {values: i === 1 ? [{}] : []}}))/' "$tmp/Bar.qml"
cat >"$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
import Quickshell.Services.UPower
ShellRoot {
    id: root
    property bool caffeineEnabled: true
    property string clockText: "Thu 12:59 PM"
    property string popupMode: ""
    property var systemStats: ({cpuText:"CPU 100%", memoryText:"RAM 15.5G"})
    property var planner: ({error:false, completed:12, tasks:Array(15)})
    property var notificationService: ({doNotDisturb:false, fullscreenQuiet:true, quiet:true, items:[]})
    property string networkText: "Wi-Fi"
    property var audio: ({muted:false})
    property string volumeText: "VOL 100%"
    property bool batteryPresent: true
    property var battery: ({percentage:1})
    property string batteryText: "BAT 100% AC"
    property string action: ""
    property var popupScreen: null
    function openPopup(mode, screen) { action = mode }
    function activateWorkspace(id) { action = "ws" + id }
    function toggleMute() { action = "mute" }
    function adjustVolume(delta) { action = String(delta) }
    BatteryView { id: batteryView; services: root; visible: false }
    VolumeControls { id: volumeView; services: root; visible: false }
    function click(item, button, expected) {
        action = ""
        item.clicked(button)
        if (action !== expected) throw Error("Expected " + expected + ", got " + action)
    }
    function buttons(item) {
        let result = []
        if (item.clicked && item.scrolled) result.push(item)
        for (const child of item.children) result = result.concat(buttons(child))
        return result
    }
    LevelIndicator { id: level; visible: false; label: "Muted"; level: 0 }
    Bar { id: bar; services: root; visible: false; implicitWidth: 1524 }
    Timer {
        running: true; interval: 300
        onTriggered: {
            if (level.filledTicks !== 0) throw Error("Muted")
            level.label = "Brightness"
            level.level = 50
            if (level.tickCount < 2 || level.filledTicks !== Math.round(level.tickCount / 2)) throw Error("Half level")
            level.level = 100
            if (level.filledTicks !== level.tickCount) throw Error("Full level")
            level.level = 125
            if (level.filledTicks !== level.tickCount) throw Error("Overdrive")
            const classic = Quickshell.env("CLASSIC") === "1"
            const zones = bar.mask?.regions
            if (bar.implicitHeight !== (classic ? 32 : 30) || bar.margins.top !== (classic ? 8 : 6))
                throw Error("Incorrect bar geometry")
            if (classic && zones[0].item.width !== bar.width) throw Error("Classic width")
            if (!classic) {
                if (zones?.length !== 3) throw Error("Expected three input regions")
                const [left, mid, right] = [zones[0].item, zones[1].item, zones[2].item]
                console.log("Segments", bar.width, left.width, mid.width, right.width)
                if (!(left.width > 300 && mid.width > 80 && right.width > 180
                        && left.x + left.width < mid.x && mid.x + mid.width < right.x
                        && Math.abs(mid.x + mid.width / 2 - bar.width / 2) <= 1
                        && right.x + right.width <= bar.width + 1)) throw Error("Overlapping or off-center bar")
            }
            const all = root.buttons(bar.contentItem)
            if (!classic) {
                const marker = all[0].parent.parent.children.find(c => c.objectName === "workspaceMarker")
                if (!marker || marker.width !== 22 || marker.height !== marker.width) throw Error("Workspace circle")
            }
            const workspace = number => all.find(b => b.text === String(number))
            if (workspace(1).foreground.toString() !== Theme.muted ||
                    workspace(2).foreground.toString() !== (classic ? Theme.muted : Theme.text) ||
                    workspace(3).foreground.toString() !== (classic ? Theme.accent : "#000000"))
                throw Error("Workspace states")
            if (workspace(10).width < 26 || workspace(10).height !== 24) throw Error("Workspace hit area")
            root.click(workspace(10), Qt.LeftButton, "ws10")
            const find = name => all.find(b => b.Accessible.name === name)
            root.click(all.find(b => b.text === "3"), Qt.LeftButton, "controls")
            root.click(all.find(b => b.text === "2"), Qt.LeftButton, "ws2")
            for (const [name, mode] of [["uv commands","uv"],["Wi-Fi","wifi"],["Bluetooth","bluetooth"],["Volume","volume"],["Battery","battery"]])
                root.click(find(name), Qt.LeftButton, mode)
            root.click(find("Volume"), Qt.RightButton, "mute")
            find("Volume").scrolled(1)
            if (root.action !== "0.05") throw Error("Scroll step")
            root.battery = {state: UPowerDeviceState.Discharging, timeToEmpty: 5400, changeRate: -8.2,
                            healthSupported: true, healthPercentage: 40.9, percentage: 0.72}
            if (batteryView.estimate !== "1h 30m" || batteryView.watts !== "8.2 W" || batteryView.health !== "41%")
                throw Error("Battery discharge readings")
            root.battery = {state: UPowerDeviceState.Charging, timeToFull: 1260, changeRate: 14, percentage: 0.72}
            if (batteryView.estimate !== "21m" || batteryView.watts !== "14.0 W") throw Error("Charging readings")
            root.audio = null
            root.batteryPresent = false
            root.battery = null
            if (find("Battery").visible || batteryView.estimate || batteryView.watts || batteryView.health || volumeView.available)
                throw Error("Unavailable device details")
            console.log("LAYOUT_OK")
            Qt.quit()
        }
    }
}
QML
check_bar() {
    env HOME="$tmp" timeout 4 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
    grep -q LAYOUT_OK "$tmp/log"
}
sed -i 's/property bool splitBar: false/property bool splitBar: true/' "$tmp/Theme.qml"
check_bar
sed -i 's/property bool splitBar: true/property bool splitBar: false/' "$tmp/Theme.qml"
CLASSIC=1 check_bar
