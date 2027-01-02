pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Bluetooth

// Keep the request alive if the user closes the popup during the BlueZ update.
Scope {
    id: power
    required property var adapter
    property int timeoutMs: 3000
    property string error: ""
    readonly property bool busy: deadline.running || unblock.running
    readonly property bool blocked: !!adapter && adapter.state === BluetoothAdapterState.Blocked

    function request(on: bool): void {
        if (!adapter || busy) return
        error = ""
        if (!on || !blocked) {
            adapter.enabled = on
            return
        }
        deadline.start()
        unblock.running = true
    }

    // BlueZ can report the new state either before or after rfkill exits.
    function resume(): void {
        if (!deadline.running || !adapter || blocked) return
        deadline.stop()
        if (adapter.state === BluetoothAdapterState.Disabled) adapter.enabled = true
    }
    onAdapterChanged: {
        deadline.stop()
        error = ""
    }
    onBlockedChanged: {
        if (!blocked) {
            error = ""
            resume()
        }
    }
    Timer {
        id: deadline
        interval: power.timeoutMs
        onTriggered: power.error = "Blocked. Check radio switch."
    }
    Process {
        id: unblock
        command: ["rfkill", "unblock", "bluetooth"]
        onExited: code => {
            if (!deadline.running) return
            if (code !== 0 && power.blocked) {
                deadline.stop()
                power.error = "Could not unblock Bluetooth."
            } else power.resume()
        }
    }
}
