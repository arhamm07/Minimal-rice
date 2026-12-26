pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Button {
    id: button
    padding: 7
    font.family: Theme.font
    font.pixelSize: Theme.fontSize
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    background: Rectangle {
        radius: 6
        color: button.down ? Theme.selected : button.hovered || button.visualFocus ? Theme.hover : "transparent"
        border.width: button.visualFocus ? 1 : 0
        border.color: Theme.accent
    }
    contentItem: Text {
        text: button.text
        textFormat: Text.PlainText
        font: button.font
        color: !button.enabled ? Theme.muted : button.hovered || button.down || button.visualFocus ? Theme.accent : Theme.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
