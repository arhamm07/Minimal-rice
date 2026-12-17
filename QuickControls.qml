pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Bluetooth
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower
import "Theme.js" as Theme

ColumnLayout {
    id: controls
    required property var services
    property int brightness: -1
    property string message: ""
    readonly property var adapter: Bluetooth.defaultAdapter
    readonly property var diagnostics: ({brightness: brightness, outputs: outputs.count,
        bluetoothAvailable: !!adapter, profile: PowerProfiles.profile,
        pendingBrightness: readBrightness.running || setBrightness.running})
    spacing: 8

    component Caption: Text {
        color: Theme.text
        font { family: Theme.font; pixelSize: Theme.fontSize }
        wrapMode: Text.Wrap
        Layout.fillWidth: true
    }
    // These short-lived processes exist only while controls are open.
    Process {
        id: readBrightness
        command: ["brightnessctl", "-m"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                const parts = text.trim().split(",");
                controls.brightness = parts.length >= 4 ? parseInt(parts[3]) : -1;
            }
        }
    }
    Process {
        id: setBrightness
        stdout: StdioCollector {
            onStreamFinished: {
                const percent = parseInt(text.trim().split(",")[3]);
                if (isFinite(percent)) {
                    if (percent !== controls.brightness) controls.services.showLevel("Brightness", percent);
                    controls.brightness = percent;
                } else readBrightness.running = true;
            }
        }
        onExited: (code, status) => {
            if (code !== 0) controls.message = "Brightness change failed. Check permissions.";
            if (code !== 0) readBrightness.running = true;
        }
    }
    function applyBrightness(value: real): void {
        if (setBrightness.running) return;
        setBrightness.command = ["brightnessctl", "-m", "set", Math.round(value) + "%"];
        setBrightness.running = true;
    }
    function launch(command: var): void {
        Quickshell.execDetached(command);
        services.closePopup();
    }

    Caption { text: "Volume  " + controls.services.volumeText.replace("VOL ", "").replace("MUTE", "Muted") }
    RowLayout {
        Layout.fillWidth: true
        FlatButton { text: controls.services.audio && controls.services.audio.muted ? "Unmute" : "Mute"; enabled: !!controls.services.audio; onClicked: controls.services.toggleMute() }
        FlatSlider {
            Layout.fillWidth: true
            enabled: !!controls.services.audio
            from: 0; to: 1; stepSize: 0.01
            value: controls.services.audio ? controls.services.audio.volume : 0
            onMoved: if (controls.services.audio) controls.services.audio.volume = value
        }
    }
    FlatComboBox {
        id: outputs
        Layout.fillWidth: true
        model: Pipewire.nodes.values.filter(n => n.isSink && !n.isStream && n.audio)
        textRole: "description"
        currentIndex: model.findIndex(n => n === controls.services.sink)
        onActivated: index => { Pipewire.preferredDefaultAudioSink = model[index]; }
        font { family: Theme.font; pixelSize: Theme.fontSize }
    }

    Caption { text: controls.brightness < 0 ? "Brightness unavailable" : "Brightness  " + controls.brightness + "%" }
    FlatSlider {
        Layout.fillWidth: true
        enabled: controls.brightness >= 0
        from: 5; to: 100; stepSize: 1
        value: controls.brightness < 0 ? 5 : controls.brightness
        onPressedChanged: if (!pressed && enabled) controls.applyBrightness(value)
        Keys.onReleased: event => {
            if ([Qt.Key_Left, Qt.Key_Right, Qt.Key_Home, Qt.Key_End].includes(event.key))
                controls.applyBrightness(value);
        }
    }

    RowLayout {
        Layout.fillWidth: true
        FlatButton {
            text: Networking.wifiEnabled ? "Wi-Fi on" : "Wi-Fi off"
            enabled: Networking.wifiHardwareEnabled
            onClicked: Networking.wifiEnabled = !Networking.wifiEnabled
        }
        FlatButton { text: "Networks"; onClicked: controls.services.openPopup("wifi", controls.services.popupScreen) }
    }


    RowLayout {
        FlatButton {
            text: !controls.adapter ? "No Bluetooth" : controls.adapter.enabled ? "Bluetooth on" : "Bluetooth off"
            enabled: !!controls.adapter
            onClicked: controls.adapter.enabled = !controls.adapter.enabled
        }
        FlatButton { text: "Devices"; onClicked: controls.services.openPopup("bluetooth", controls.services.popupScreen) }
    }
    Caption {
        visible: text !== ""
        color: Theme.muted
        text: {
            if (!controls.adapter) return "";
            const connected = controls.adapter.devices.values.filter(d => d.connected);
            return connected.length ? connected.map(d => d.name).join(", ") : "";
        }
    }

    RowLayout {
        Layout.fillWidth: true
        FlatButton {
            id: caffeine
            text: checked ? "Caffeine on" : "Caffeine off"
            checkable: true
            checked: controls.services.caffeineEnabled
            onToggled: controls.services.caffeineEnabled = checked
            Accessible.description: "Keep the screen awake and pause automatic idle locking"
        }
        Caption {
            text: caffeine.checked ? "Screen awake · Auto-lock paused" : "Keep screen awake"
            color: caffeine.checked ? Theme.accent : Theme.muted
        }
    }

    Caption { text: "Power profile" }
    FlatComboBox {
        Layout.fillWidth: true
        model: PowerProfiles.hasPerformanceProfile ? ["Power saver", "Balanced", "Performance"] : ["Power saver", "Balanced"]
        currentIndex: PowerProfiles.profile === PowerProfile.PowerSaver ? 0 : PowerProfiles.profile === PowerProfile.Performance ? 2 : 1
        onActivated: index => { PowerProfiles.profile = index === 0 ? PowerProfile.PowerSaver : index === 2 ? PowerProfile.Performance : PowerProfile.Balanced; }
        font { family: Theme.font; pixelSize: Theme.fontSize }
    }
    Caption { text: controls.message; visible: text !== ""; color: Theme.warning }
}
