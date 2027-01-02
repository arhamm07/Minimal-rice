pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower

ColumnLayout {
    id: controls
    required property var services
    property int brightness: -1
    property string message: ""
    readonly property var power: services.bluetoothPower
    readonly property var adapter: power.adapter
    readonly property var diagnostics: ({brightness: brightness, outputs: outputs.count,
        bluetoothAvailable: !!adapter, profile: PowerProfiles.profile,
        pendingBrightness: readBrightness.running || setBrightness.running})
    spacing: 9

    component Divider: Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: Theme.border
    }
    component Heading: RowLayout {
        required property string glyph
        required property string title
        property string detail: ""
        property bool reading: false
        id: heading
        Layout.fillWidth: true
        spacing: 8
        Text {
            Layout.preferredWidth: 18
            horizontalAlignment: Text.AlignHCenter
            text: heading.glyph
            color: Theme.accent
            font { family: Theme.iconFont; pixelSize: Theme.iconSize }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            spacing: 2
            Text {
                Layout.fillWidth: true
                text: heading.title
                elide: Text.ElideRight
                color: Theme.text
                font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
            }
            Text {
                Layout.fillWidth: true
                visible: !heading.reading && text !== ""
                text: heading.detail
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: Theme.muted
                font { family: Theme.font; pixelSize: Theme.smallSize }
            }
        }
        Text {
            visible: heading.reading
            text: heading.reading ? heading.detail : ""
            color: Theme.accent
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    component Toggle: Switch {
        id: toggle
        padding: 0
        implicitWidth: 40
        implicitHeight: 30
        focusPolicy: Qt.StrongFocus
        hoverEnabled: true
        indicator: Rectangle {
            anchors.centerIn: parent
            width: 22; height: 22; radius: 11
            color: toggle.hovered || toggle.visualFocus ? Theme.selected : "transparent"
            border.color: toggle.visualFocus ? Theme.accent : "transparent"
            opacity: toggle.enabled ? 1 : 0.45
            Rectangle {
                anchors.centerIn: parent
                width: 10; height: 10; radius: 5
                color: toggle.checked ? Theme.accent : "transparent"
                border.color: toggle.checked ? Theme.accent : Theme.muted
                scale: toggle.down ? 0.8 : 1
            }
        }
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
        controls.message = "";
        setBrightness.command = ["brightnessctl", "-m", "set", Math.round(value) + "%"];
        setBrightness.running = true;
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 4
        VolumeControls { Layout.fillWidth: true; services: controls.services }
        FlatComboBox {
            id: outputs
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            Accessible.name: "Audio output"
            model: Pipewire.nodes.values.filter(n => n.isSink && !n.isStream && n.audio)
            textRole: "description"
            displayText: controls.services.sink?.description || (count ? "Select output" : "No audio output")
            enabled: count > 0
            currentIndex: model.findIndex(n => n === controls.services.sink)
            onActivated: index => { Pipewire.preferredDefaultAudioSink = model[index]; }
        }
    }

    Divider {}
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 4
        Heading {
            glyph: "\uf185"
            title: externalScreens.count ? "Laptop brightness" : "Brightness"
            reading: true
            detail: controls.brightness < 0 ? "Unavailable" : Math.round(light.value) + "%"
        }
        FlatSlider {
            id: light
            Layout.fillWidth: true
            Accessible.name: "Brightness"
            enabled: controls.brightness >= 0
            from: 5; to: 100; stepSize: 1
            value: controls.brightness < 0 ? 5 : controls.brightness
            onPressedChanged: if (!pressed && enabled) controls.applyBrightness(value)
            Keys.onReleased: event => {
                if ([Qt.Key_Left, Qt.Key_Right, Qt.Key_Home, Qt.Key_End].includes(event.key))
                    controls.applyBrightness(value);
            }
        }
        Text {
            Layout.fillWidth: true
            text: controls.message
            visible: text !== ""
            wrapMode: Text.Wrap
            color: Theme.warning
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }

    Repeater {
        id: externalScreens
        model: Quickshell.screens.map(s => s.name).filter(name => /^(HDMI-A|DP|DVI-[DI])-/.test(name))
        delegate: ColumnLayout {
            id: monitor
            required property string modelData
            property int percent: -1
            property int maximum: 0
            property string error: ""
            Layout.fillWidth: true
            spacing: 4

            function request(level: int): void {
                if (ddc.running) return;
                error = "";
                const args = ["python3", Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/monitor_brightness.py", modelData];
                if (level >= 0) args.push(String(level), String(maximum));
                ddc.command = args;
                ddc.running = true;
            }
            Component.onCompleted: {
                percent = controls.services.monitorBrightness[modelData] ?? -1;
                if (percent >= 0) externalLight.value = percent;
                request(-1);
            }
            function acceptResult(result: var): void {
                if (result.error) {
                    delete controls.services.monitorBrightness[modelData];
                    percent = -1;
                    error = result.error;
                    return;
                }
                maximum = result.maximum;
                percent = result.percent;
                externalLight.value = percent;
                controls.services.monitorBrightness[modelData] = percent;
            }
            Process {
                id: ddc
                stdout: StdioCollector {
                    onStreamFinished: {
                        try {
                            monitor.acceptResult(JSON.parse(text));
                        } catch (e) { monitor.acceptResult({error: "Monitor unavailable"}); }
                    }
                }
                onExited: code => { if (code !== 0) monitor.acceptResult({error: "Monitor unavailable"}); }
            }
            Divider { Layout.bottomMargin: 6 }
            RowLayout {
                Layout.fillWidth: true
                Heading {
                    glyph: "\uf108"
                    title: "Monitor · " + monitor.modelData
                    reading: true
                    detail: monitor.error ? "" : monitor.percent < 0 ? "Reading…" : Math.round(externalLight.value) + "%"
                }
                FlatButton {
                    visible: monitor.error !== ""
                    text: "Retry"
                    onClicked: monitor.request(-1)
                }
            }
            FlatSlider {
                id: externalLight
                Layout.fillWidth: true
                Accessible.name: "External brightness " + monitor.modelData
                from: 0; to: 100; stepSize: 1
                // Reserve the row while waiting for the first confirmed reading.
                opacity: monitor.percent >= 0 ? 1 : 0
                enabled: monitor.maximum > 0 && !ddc.running && monitor.error === ""
                visible: monitor.error === ""
                onPressedChanged: if (!pressed && enabled && value !== monitor.percent)
                    monitor.request(Math.round(value))
                onMoved: if (!pressed && enabled && !monitor.error && value !== monitor.percent)
                    monitor.request(Math.round(value))
            }
            Text {
                Layout.fillWidth: true
                text: monitor.error
                visible: text !== ""
                color: Theme.warning
                wrapMode: Text.Wrap
                font { family: Theme.font; pixelSize: Theme.fontSize }
            }
        }
    }

    Divider {}
    RowLayout {
        Layout.fillWidth: true
        Heading { glyph: "\uf1eb"; title: "Wi-Fi" }
        FlatButton { text: "Networks  ›"; onClicked: controls.services.openDevicePage("wifi") }
        Toggle {
            Accessible.name: "Wi-Fi"
            enabled: Networking.wifiHardwareEnabled
            checked: Networking.wifiEnabled
            onToggled: Networking.wifiEnabled = checked
        }
    }

    Divider {}
    RowLayout {
        Layout.fillWidth: true
        Heading {
            glyph: "\uf293"
            title: "Bluetooth"
            detail: !controls.adapter ? "Unavailable" : controls.power.busy ? "Turning on…"
                : controls.power.error || (controls.power.blocked ? "Blocked" : !controls.adapter.enabled ? "Off"
                : controls.adapter.devices.values.filter(d => d.connected).map(d => d.name).join(", ") || "No connected devices")
        }
        FlatButton { text: "Devices  ›"; onClicked: controls.services.openDevicePage("bluetooth") }
        Toggle {
            Accessible.name: "Bluetooth"
            enabled: !!controls.adapter && !controls.power.busy
            checked: controls.power.busy || (!!controls.adapter && controls.adapter.enabled)
            onToggled: controls.power.request(checked)
        }
    }

    Divider {}
    RowLayout {
        Layout.fillWidth: true
        Heading {
            glyph: "\uf0f4"
            title: "Caffeine"
            detail: controls.services.caffeineEnabled ? "Auto-lock paused" : "Keep screen awake"
        }
        Toggle {
            Accessible.name: "Caffeine"
            Accessible.description: "Keep the screen awake and pause automatic idle locking"
            checked: controls.services.caffeineEnabled
            onToggled: controls.services.caffeineEnabled = checked
        }
    }

    Divider {}
    RowLayout {
        Layout.fillWidth: true
        Heading { glyph: "\uf0e7"; title: "Power profile" }
        FlatComboBox {
            Layout.preferredWidth: 158
            Accessible.name: "Power profile"
            model: PowerProfiles.hasPerformanceProfile ? ["Power saver", "Balanced", "Performance"] : ["Power saver", "Balanced"]
            currentIndex: PowerProfiles.profile === PowerProfile.PowerSaver ? 0 : PowerProfiles.profile === PowerProfile.Performance ? 2 : 1
            onActivated: index => { PowerProfiles.profile = index === 0 ? PowerProfile.PowerSaver : index === 2 ? PowerProfile.Performance : PowerProfile.Balanced; }
        }
    }
}
