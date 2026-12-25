pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: volume
    required property var services
    readonly property bool available: !!services.audio
    spacing: 4

    RowLayout {
        Layout.fillWidth: true
        spacing: 8
        Text {
            Layout.preferredWidth: 18
            horizontalAlignment: Text.AlignHCenter
            text: volume.services.audio?.muted ? "\uf026" : "\uf028"
            color: Theme.accent
            font { family: Theme.iconFont; pixelSize: Theme.iconSize }
        }
        Text {
            text: "Volume"
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.labelSize }
        }
        Text {
            Layout.fillWidth: true
            text: volume.available ? volume.services.volumeText.replace("VOL ", "").replace("MUTE", "Muted") : "Unavailable"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.smallSize }
        }
        FlatButton {
            text: volume.services.audio?.muted ? "Unmute" : "Mute"
            enabled: volume.available
            onClicked: volume.services.toggleMute()
        }
    }
    FlatSlider {
        Layout.fillWidth: true
        Accessible.name: "Volume"
        enabled: volume.available
        from: 0; to: 1; stepSize: 0.01
        value: volume.services.audio?.volume ?? 0
        onMoved: if (volume.available) volume.services.audio.volume = value
    }
}
