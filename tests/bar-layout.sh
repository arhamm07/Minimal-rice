#!/bin/bash
# Render the real bar with a full set of controls and ten workspaces, outside the session.
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp Bar.qml Theme.qml "$tmp/"
sed -i 's/model: Hyprland.workspaces.values.*/model: Array.from({length: 10}, (_, i) => ({name: String(i + 1), active: i === 2, urgent: false}))/' "$tmp/Bar.qml"
cat >"$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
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
    Bar { id: bar; services: root; visible: false; implicitWidth: 1524 }
    Timer {
        running: true; interval: 300
        onTriggered: {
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
