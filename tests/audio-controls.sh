#!/bin/bash
# Exercise the real controls against a private graph, without connecting to PipeWire.
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp VolumeControls.qml AudioChannel.qml Theme.qml TickTrack.qml Flat{Slider,Button,ComboBox}.qml "$tmp/"
mkdir "$tmp/audio"
sed -i 's/^import Quickshell.Services.Pipewire$/import "audio"/' "$tmp/VolumeControls.qml"
echo 'singleton Pipewire 1.0 Pipewire.qml' > "$tmp/audio/qmldir"
echo "PwObjectTracker 1.0 PwObjectTracker.qml" >> "$tmp/audio/qmldir"
cat > "$tmp/audio/Pipewire.qml" <<'QML'
pragma Singleton
import QtQuick
QtObject {
    property var defaultAudioSource: null
    property var preferredDefaultAudioSink: null
    property var nodes: ({values: []})
}
QML
echo 'import QtQuick
QtObject { property var objects }' > "$tmp/audio/PwObjectTracker.qml"
cat > "$tmp/shell.qml" <<'QML'
import Quickshell
import QtQuick
import "audio"
ShellRoot {
    id: root
    Component {
        id: factory
        QtObject {
            property string name
            property string description: name
            property bool isStream
            property bool isSink
            property bool ready: true
            property var properties: ({"application.name": name})
            property QtObject audio: QtObject {
                property real volume: 0.5
                property bool muted: false
            }
        }
    }
    function node(name, sink, stream) {
        return factory.createObject(root, { name, isStream: stream, isSink: sink })
    }
    property var sink: node("Speakers", true, false)
    property var audio: sink.audio
    property string volumeText: "VOL 50%"
    VolumeControls { id: mixer; services: root; width: 368 }
    function find(item, name) {
        if (item.Accessible.name === name) return item
        for (const child of item.children) {
            const match = find(child, name)
            if (match) return match
        }
        return null
    }
    Timer {
        running: true; interval: 100
        onTriggered: {
            const mic = root.node("USB", false, false)
            const app = root.node("Music", false, true)
            const other = root.node("Browser", false, true)
            const output = root.node("Headphones", true, false)
            Pipewire.defaultAudioSource = mic
            Pipewire.nodes = {values:[root.sink, output, mic, app, other, root.node("Recorder", true, true)]}
            const control = name => root.find(mixer, name)
            if (!control("Volume") || control("Microphone")) throw Error("Compact mixer")
            if (mixer.expanded !== false) throw Error("Missing expanded mixer")
            mixer.expanded = true
            const outputs = control("Audio output")
            if (outputs.count !== 2 || control("Recorder")) throw Error("Wrong node direction")
            outputs.activated(1)
            if (Pipewire.preferredDefaultAudioSink !== output) throw Error("Output switch")
            control("Mute Microphone").clicked()
            control("Microphone").value = 0.2
            control("Microphone").moved()
            control("Music").value = 0.8
            control("Music").moved()
            if (!mic.audio.muted || mic.audio.volume !== 0.2 || app.audio.volume !== 0.8
                    || root.audio.volume !== 0.5 || control("Browser").value !== 0.5)
                throw Error("Channels are not independent")
            Pipewire.defaultAudioSource = null
            Pipewire.nodes = {values:[]}
            if (outputs.enabled || control("Microphone").enabled || control("Music"))
                throw Error("Disconnected nodes remain active")
            console.log("AUDIO_OK")
            Qt.quit()
        }
    }
}
QML
env QT_QPA_PLATFORMTHEME=basic QT_QPA_PLATFORM=offscreen XDG_RUNTIME_DIR="$tmp" HOME="$tmp" timeout 4 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q AUDIO_OK "$tmp/log"
if grep -q "TypeError:.*verticalCenter" "$tmp/log"; then exit 1; fi
