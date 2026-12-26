pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell.Services.Pipewire

ColumnLayout {
    id: volume
    required property var services
    property bool expanded: false
    readonly property bool available: !!services.audio
    spacing: 4

    AudioChannel {
        label: "Volume"
        audio: volume.services.audio
        glyph: audio?.muted ? "\uf026" : "\uf028"
    }
    Loader {
        active: volume.expanded
        visible: active
        Layout.fillWidth: true
        sourceComponent: ColumnLayout {
            id: mixer
            spacing: 10
            readonly property var source: Pipewire.defaultAudioSource
            readonly property var streams: Pipewire.nodes.values.filter(n => n.isStream && !n.isSink && n.audio)
            PwObjectTracker {
                objects: mixer.source ? [mixer.source, ...mixer.streams] : mixer.streams
            }
            FlatComboBox {
                Layout.fillWidth: true
                Layout.preferredWidth: 0
                Accessible.name: "Audio output"
                model: Pipewire.nodes.values.filter(n => n.isSink && !n.isStream && n.audio)
                textRole: "description"
                displayText: volume.services.sink?.description || (count ? "Select output" : "No audio output")
                enabled: count > 0
                currentIndex: model.findIndex(n => n === volume.services.sink)
                onActivated: index => { if (model[index]) Pipewire.preferredDefaultAudioSink = model[index]; }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
            AudioChannel {
                label: "Microphone"
                audio: mixer.source?.ready ? mixer.source.audio : null
                glyph: audio?.muted ? "\uf131" : "\uf130"
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
            Text {
                text: "Applications"
                color: Theme.text
                font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
            }
            Text {
                visible: !mixer.streams.length
                text: "No applications playing audio"
                color: Theme.muted
                font { family: Theme.font; pixelSize: Theme.fontSize }
            }
            Repeater {
                model: mixer.streams
                delegate: AudioChannel {
                    required property var modelData
                    audio: modelData?.ready ? modelData.audio : null
                    label: (audio && modelData.properties["application.name"]) || modelData?.description || modelData?.name || "Application"
                    glyph: "\uf001"
                }
            }
        }
    }
}
