pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import "Theme.js" as Theme

Button {
    id: button
    padding: 7
    font.family: Theme.font
    font.pixelSize: Theme.fontSize
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    background: Rectangle {
        radius: 4
        color: button.down ? Theme.selected : button.hovered || button.activeFocus ? Theme.hover : "transparent"
        border.width: button.activeFocus ? 1 : 0
        border.color: Theme.accent
    }
    contentItem: Text {
        text: button.text
        textFormat: Text.PlainText
        font: button.font
        color: button.enabled ? Theme.text : Theme.muted
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
