pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Slider {
    id: slider
    implicitHeight: 26
    background: Rectangle {
        x: slider.leftPadding
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        width: slider.availableWidth
        height: 3
        color: "#35404b"
        Rectangle { width: slider.visualPosition * parent.width; height: parent.height; color: "#a9b9c9" }
    }
    handle: Rectangle {
        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        implicitWidth: 10
        implicitHeight: 16
        color: slider.pressed ? "#d4dbe2" : "#a9b9c9"
        border.width: slider.activeFocus ? 1 : 0
        border.color: "#ffffff"
    }
}
