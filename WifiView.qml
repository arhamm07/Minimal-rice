pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Networking

ColumnLayout {
    id: view
    required property var services
    required property bool nested
    readonly property var wifi: Networking.devices.values.find(d => d.type === DeviceType.Wifi) || null
    property var scanDevice: null
    property var pending: null
    property var passwordNetwork: null
    property var disconnectNetwork: null
    property string message: ""
    readonly property var networks: wifi ? wifi.networks.values.filter(n => n.name !== "").slice().sort((a,b) =>
        Number(b.connected)-Number(a.connected) || Number(b.known)-Number(a.known) || b.signalStrength-a.signalStrength || a.name.localeCompare(b.name)) : []
    readonly property var diagnostics: ({available: !!wifi, enabled: Networking.wifiEnabled, scanning: !!scanDevice,
        networks: networks.map(n => ({name:n.name,connected:n.connected,known:n.known,security:n.security,strength:n.signalStrength})), busy: !!pending})
    spacing: 12
    function stopScan(): void { scanLimit.stop(); if (scanDevice) scanDevice.scannerEnabled=false; scanDevice=null; }
    function startScan(): bool {
        if (!wifi || !Networking.wifiEnabled || wifi.scannerEnabled) return false;
        scanDevice=wifi; scanDevice.scannerEnabled=true; scanLimit.restart(); return true;
    }
    function choose(network: var): void {
        if (pending || network.stateChanging) return;
        message="";
        if (network.connected) { disconnectNetwork=network; return; }
        if (network.known || network.security===WifiSecurityType.Open || network.security===WifiSecurityType.Owe) {
            pending=network; network.connect(); operationLimit.restart();
        } else if ([WifiSecurityType.WpaPsk,WifiSecurityType.Wpa2Psk,WifiSecurityType.Sae].includes(network.security)) {
            passwordNetwork=network; password.text=""; Qt.callLater(() => password.forceActiveFocus());
        } else message="This network needs enterprise or legacy settings. Use Advanced setup.";
    }
    function connectPassword(): void {
        if (!passwordNetwork || password.text.length===0 || pending) return;
        pending=passwordNetwork; pending.connectWithPsk(password.text); password.text=""; passwordNetwork=null; operationLimit.restart();
    }
    Connections {
        target: view.pending
        function onConnectionFailed(reason: int): void {
            const network=view.pending; operationLimit.stop(); view.pending=null;
            view.message="Connection failed: " + ConnectionFailReason.toString(reason);
            if (reason===ConnectionFailReason.NoSecrets && network && [WifiSecurityType.WpaPsk,WifiSecurityType.Wpa2Psk,WifiSecurityType.Sae].includes(network.security)) {
                view.passwordNetwork=network; Qt.callLater(() => password.forceActiveFocus());
            }
        }
        function onConnectedChanged(): void {
            if (view.pending && view.pending.connected) { view.message="Connected."; operationLimit.stop(); view.pending=null; }
        }
    }
    Timer { id: scanLimit; interval:15000; onTriggered:view.stopScan() }
    Timer { id: operationLimit; interval:45000; onTriggered: { view.pending=null;view.message="Still waiting. Check the network or retry."; } }
    Component.onDestruction: { if (scanDevice) scanDevice.scannerEnabled=false; password.text=""; }
    RowLayout {
        Layout.fillWidth: true
        spacing: 12
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            spacing: 3
            Text {
                Layout.fillWidth: true
                text: Networking.wifiEnabled ? "Wi-Fi on" : "Wi-Fi off"
                color: Theme.text
                font { family: Theme.font; pixelSize: Theme.labelSize }
            }
            Text {
                Layout.fillWidth: true
                text: view.wifi ? view.wifi.name + (view.scanDevice ? " · Scanning…" : "") : "No Wi-Fi adapter"
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: Theme.muted
                font { family: Theme.font; pixelSize: Theme.smallSize }
            }
        }
        FlatButton {
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            text: view.scanDevice ? "Stop scan" : "Refresh"
            enabled: !!view.wifi && Networking.wifiEnabled && (!view.wifi.scannerEnabled || !!view.scanDevice)
            onClicked: { if (view.scanDevice) view.stopScan(); else view.startScan(); }
        }
    }
    ListView {
        id:list
        Layout.fillWidth:true
        Layout.fillHeight: true
        implicitHeight: 90
        clip:true;spacing:6;reuseItems:true
        model:Networking.wifiEnabled ? view.networks : []
        ScrollBar.vertical:ScrollBar {}
        delegate:Rectangle {
            id:row
            required property var modelData
            width:list.width;height:56;radius:3
            color:modelData.connected ? Theme.selected : "transparent"
            RowLayout {
                anchors {fill:parent;margins:10} spacing:10
                Text { text:"\uf1eb";color:row.modelData.connected ? Theme.accent : Theme.muted;font {family:Theme.iconFont;pixelSize:16} }
                ColumnLayout {
                    Layout.fillWidth:true;spacing:4
                    Text { Layout.fillWidth:true;text:row.modelData.name;textFormat:Text.PlainText;elide:Text.ElideRight;color:Theme.text;font {family:Theme.font;pixelSize:Theme.fontSize} }
                    Text { Layout.fillWidth:true;text:(row.modelData.connected ? "Connected" : row.modelData.known ? "Saved" : WifiSecurityType.toString(row.modelData.security)) + " · " + Math.round(row.modelData.signalStrength*100) + "% signal";elide:Text.ElideRight;color:Theme.muted;font {family:Theme.font;pixelSize:Theme.smallSize} }
                }
                FlatButton { text:row.modelData.stateChanging ? "Working…" : row.modelData.connected ? "Disconnect" : "Connect";enabled:!view.pending && !row.modelData.stateChanging;onClicked:view.choose(row.modelData) }
            }
        }
        Text { anchors.centerIn:parent;visible:list.count===0;text:Networking.wifiEnabled ? "Press Refresh to find networks" : "Enable Wi-Fi in quick controls";color:Theme.muted;font {family:Theme.font;pixelSize:Theme.smallSize} }
    }
    ColumnLayout {
        visible:!!view.passwordNetwork;Layout.fillWidth:true;spacing:8
        Text { Layout.fillWidth:true;text:view.passwordNetwork ? "Password for " + view.passwordNetwork.name : "";elide:Text.ElideRight;color:Theme.accent;font {family:Theme.font;pixelSize:Theme.smallSize} }
        TextField {
            id:password;Layout.fillWidth:true;echoMode:TextInput.Password;placeholderText:"Wi-Fi password";selectByMouse:true
            color:Theme.text;placeholderTextColor:Theme.muted;font {family:Theme.font;pixelSize:Theme.fontSize}
            background:Rectangle {radius:5;color:Theme.surface;border.color:password.activeFocus ? Theme.accent : Theme.border}
            onAccepted:view.connectPassword()
        }
        RowLayout {
            FlatButton {text:"Cancel";onClicked: {password.text="";view.passwordNetwork=null;} }
            FlatButton {text:"Join network";enabled:password.text.length>0;onClicked:view.connectPassword() }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        visible:!!view.disconnectNetwork
        Text { Layout.fillWidth:true;text:"Disconnect current network?";color:Theme.warning;font {family:Theme.font;pixelSize:Theme.smallSize} }
        FlatButton {text:"Cancel";onClicked:view.disconnectNetwork=null}
        FlatButton {text:"Disconnect";onClicked: {view.disconnectNetwork.disconnect();view.disconnectNetwork=null;} }
    }
    Text { Layout.fillWidth:true;visible:view.message!=="";text:view.message;wrapMode:Text.Wrap;color:Theme.warning;font {family:Theme.font;pixelSize:Theme.smallSize} }
    RowLayout {
        Layout.fillWidth: true
        FlatButton {
            text: view.nested ? "Back" : "Close"
            onClicked: view.nested ? view.services.openDevicePage("controls") : view.services.closePopup()
        }
        Item {Layout.fillWidth:true}
        FlatButton {text:"Advanced";onClicked: {Quickshell.execDetached(["nm-connection-editor"]);view.services.closePopup();} }
    }
}
