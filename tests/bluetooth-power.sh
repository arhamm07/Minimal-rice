#!/bin/bash
# Simulate BlueZ changes and intercept rfkill. Never touch the host radio.
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp BluetoothPower.qml "$tmp/"
cat > "$tmp/rfkill" <<'SH'
#!/bin/sh
[ "$*" = "unblock bluetooth" ] || exit 2
echo call >> "$HOME/calls"
[ "$(wc -l < "$HOME/calls")" -ne 3 ]
SH
chmod +x "$tmp/rfkill"
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
import Quickshell.Bluetooth
ShellRoot {
    QtObject {
        id: radio
        property bool enabled: false
        property int state: BluetoothAdapterState.Blocked
    }
    BluetoothPower { id: power; adapter: radio; timeoutMs: 600 }
    Timer {
        property int step: 0
        running: true; repeat: true; interval: 150
        onTriggered: {
            switch (step++) {
            case 0:
                if (radio.enabled || power.busy) throw Error("Unexpected startup")
                power.request(true)
                power.request(true)
                break
            case 1:
                if (!power.busy || radio.enabled) throw Error("Must wait for BlueZ")
                radio.state = BluetoothAdapterState.Disabled
                break
            case 2:
                if (!radio.enabled || power.busy) throw Error("Unblock failed")
                radio.state = BluetoothAdapterState.Enabled
                power.request(false)
                if (radio.enabled) throw Error("Off")
                radio.state = BluetoothAdapterState.Disabled
                power.request(true)
                if (!radio.enabled) throw Error("Normal power on")
                power.request(false)
                radio.state = BluetoothAdapterState.Blocked
                power.request(true)
                break
            case 8:
                if (radio.enabled || power.busy || !power.error) throw Error("Persistent block")
                power.request(true)
                break
            case 10:
                if (radio.enabled || power.busy || !power.error) throw Error("Command failure")
                radio.state = BluetoothAdapterState.Disabled
                if (radio.enabled) throw Error("Stale request")
                console.log("BLUETOOTH_OK")
                Qt.quit()
            }
        }
    }
}
QML
env PATH="$tmp:$PATH" QT_QPA_PLATFORMTHEME=basic QT_QPA_PLATFORM=offscreen XDG_RUNTIME_DIR="$tmp" HOME="$tmp" timeout 5 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q BLUETOOTH_OK "$tmp/log"
test "$(wc -l < "$tmp/calls")" -eq 3
