pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Button {
    id: button
    padding: 8
    font.family: "Noto Sans Mono"
    font.pixelSize: 12
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    background: Rectangle {
        color: button.down ? "#485664" : button.hovered || button.activeFocus ? "#35404b" : "#252b32"
        border.width: button.activeFocus ? 1 : 0
        border.color: "#a9b9c9"
    }
    contentItem: Text {
        text: button.text
        font: button.font
        color: button.enabled ? "#d4dbe2" : "#757f89"
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
}
