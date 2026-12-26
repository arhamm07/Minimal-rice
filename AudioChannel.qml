import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: channel
    required property string label
    required property string glyph
    required property var audio
    Layout.fillWidth: true
    spacing: 4

    RowLayout {
        Layout.fillWidth: true
        spacing: 8
        Text {
            Layout.preferredWidth: 18
            horizontalAlignment: Text.AlignHCenter
            text: channel.glyph
            color: Theme.accent
            font { family: Theme.iconFont; pixelSize: Theme.iconSize }
        }
        Text {
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            text: channel.label
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
        }
        Text {
            text: !channel.audio ? "Unavailable" : channel.audio.muted ? "Muted" : Math.round(channel.audio.volume * 100) + "%"
            color: channel.audio ? Theme.accent : Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        FlatButton {
            text: channel.audio?.muted ? "Unmute" : "Mute"
            Accessible.name: text + " " + channel.label
            enabled: !!channel.audio
            onClicked: if (channel.audio) channel.audio.muted = !channel.audio.muted
        }
    }
    FlatSlider {
        Layout.fillWidth: true
        Accessible.name: channel.label
        enabled: !!channel.audio
        from: 0; to: 1; stepSize: 0.01
        value: channel.audio?.volume ?? 0
        onMoved: if (channel.audio) channel.audio.volume = value
    }
}
