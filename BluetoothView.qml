pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell.Bluetooth

ColumnLayout {
    id: widget
    required property var services
    required property bool nested
    readonly property var power: services.bluetoothPower
    readonly property var adapter: power.adapter
    property var scanAdapter: null
    property var pendingDevice: null
    property string operation: ""
    property string message: ""
    readonly property var devices: adapter ? adapter.devices.values.slice().sort((a,b) =>
        Number(b.connected)-Number(a.connected) || Number(b.paired)-Number(a.paired) || a.name.localeCompare(b.name)) : []
    readonly property var diagnostics: ({available: !!adapter, enabled: adapter ? adapter.enabled : false,
        scanning: scanAdapter ? scanAdapter.discovering : false, ownsScan: !!scanAdapter,
        devices: devices.map(d => ({name:d.name, address:d.address, connected:d.connected, paired:d.paired, pairing:d.pairing})), operation:operation, message:message})
    spacing: 10

    function stopScan(): void {
        scanTimeout.stop();
        if (scanAdapter) scanAdapter.discovering = false;
        scanAdapter = null;
    }
    function startScan(): bool {
        if (!adapter || !adapter.enabled || adapter.discovering) return false;
        scanAdapter = adapter;
        scanAdapter.discovering = true;
        scanTimeout.restart();
        return true;
    }
    function act(device: var): void {
        if (pendingDevice || !device || device.blocked) return;
        pendingDevice = device;
        message = "";
        if (device.connected) { operation = "disconnect"; device.disconnect(); }
        else if (device.paired) { operation = "connect"; device.connect(); }
        else { operation = "pair"; device.pair(); }
        operationTimeout.restart();
    }
    function finish(text: string): void {
        operationTimeout.stop();
        message = text;
        pendingDevice = null;
        operation = "";
    }
    function cancelPairing(): void {
        if (pendingDevice && pendingDevice.pairing) pendingDevice.cancelPair();
        finish("Pairing cancelled.");
    }
    Connections {
        target: widget.pendingDevice
        function onPairedChanged(): void {
            if (widget.operation === "pair" && widget.pendingDevice.paired) {
                widget.operation = "connect";
                widget.pendingDevice.connect();
                operationTimeout.restart();
            }
        }
        function onConnectedChanged(): void {
            if (widget.operation === "connect" && widget.pendingDevice.connected) widget.finish("Connected.");
            else if (widget.operation === "disconnect" && !widget.pendingDevice.connected) widget.finish("Disconnected.");
        }
        function onPairingChanged(): void {
            if (widget.operation === "pair" && !widget.pendingDevice.pairing && !widget.pendingDevice.paired)
                widget.finish("Pairing did not complete. Put the device in pairing mode and retry.");
        }
        function onStateChanged(): void {
            if (widget.operation === "connect" && widget.pendingDevice.state === BluetoothDeviceState.Disconnected)
                widget.finish("Connection failed. Check that the device is powered on and nearby.");
        }
    }
    Timer { id: scanTimeout; interval: 20000; onTriggered: widget.stopScan() }
    Timer { id: operationTimeout; interval: 30000; onTriggered: {
        if (widget.pendingDevice && widget.pendingDevice.pairing) widget.pendingDevice.cancelPair();
        widget.finish("Request timed out. Check the device and try again.");
    } }
    Component.onDestruction: {
        if (scanAdapter) scanAdapter.discovering = false;
    }

    RowLayout {
        Layout.fillWidth: true
        FlatButton {
            text: !widget.adapter ? "No adapter" : widget.power.busy ? "Turning on…" : widget.adapter.enabled ? "Bluetooth on" : "Bluetooth off"
            enabled: !!widget.adapter && !widget.pendingDevice && !widget.power.busy
            onClicked: { widget.stopScan(); widget.message = ""; widget.power.request(!widget.adapter.enabled); }
        }
        Item { Layout.fillWidth: true }
        FlatButton {
            text: widget.scanAdapter ? "Stop scan" : "Scan nearby"
            enabled: !!widget.adapter && widget.adapter.enabled && (!widget.adapter.discovering || !!widget.scanAdapter)
            onClicked: { if (widget.scanAdapter) widget.stopScan(); else widget.startScan(); }
        }
    }
    Text {
        Layout.fillWidth: true
        visible: !!widget.scanAdapter
        text: "Scanning…"
        color: Theme.muted
        wrapMode: Text.Wrap
        font { family: Theme.font; pixelSize: Theme.smallSize }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        Layout.fillHeight: true
        implicitHeight: 80
        clip: true
        spacing: 6
        model: widget.adapter && widget.adapter.enabled ? widget.devices : []
        reuseItems: true
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property var modelData
            width: list.width
            height: 56
            radius: 3
            color: row.modelData.connected ? Theme.selected : "transparent"
            RowLayout {
                anchors { fill: parent; margins: 10 }
                spacing: 10
                Text {
                    text: row.modelData.icon && row.modelData.icon.includes("audio") ? "\uf025" : "\uf293"
                    color: row.modelData.connected ? Theme.accent : Theme.muted
                    font { family: Theme.iconFont; pixelSize: 16 }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Text {
                        Layout.fillWidth: true
                        text: row.modelData.name || row.modelData.address
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        color: Theme.text
                        font { family: Theme.font; pixelSize: Theme.fontSize }
                    }
                    Text {
                        Layout.fillWidth: true
                        text: row.modelData.blocked ? "Blocked" : row.modelData.pairing ? "Pairing..."
                            : row.modelData.connected ? "Connected" + (row.modelData.batteryAvailable ? " · " + Math.round(row.modelData.battery*100) + "% battery" : "")
                            : row.modelData.paired ? "Paired" : "Nearby"
                        elide: Text.ElideRight
                        color: row.modelData.connected ? Theme.accent : Theme.muted
                        font { family: Theme.font; pixelSize: Theme.smallSize }
                    }
                }
                FlatButton {
                    text: widget.pendingDevice === row.modelData ? "Working..." : row.modelData.pairing ? "Pairing..." : row.modelData.connected ? "Disconnect" : row.modelData.paired ? "Connect" : "Pair"
                    enabled: !widget.pendingDevice && !row.modelData.blocked && !row.modelData.pairing
                    onClicked: widget.act(row.modelData)
                }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: list.count === 0
            text: "No devices yet"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    Text {
        Layout.fillWidth: true
        text: widget.power.error || (widget.operation === "pair" ? "Check the pairing code."
            : widget.operation === "connect" ? "Connecting..." : widget.operation === "disconnect" ? "Disconnecting..." : widget.message)
        visible: text !== ""
        wrapMode: Text.Wrap
        color: Theme.accent
        font { family: Theme.font; pixelSize: Theme.smallSize }
    }
    FlatButton { visible: widget.operation === "pair"; text: "Cancel pairing"; onClicked: widget.cancelPairing() }
    FlatButton {
        text: widget.nested ? "Back" : "Close"
        onClicked: widget.nested ? widget.services.openDevicePage("controls") : widget.services.closePopup()
    }
}
