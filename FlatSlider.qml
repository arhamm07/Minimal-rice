pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Slider {
    id: slider
    implicitHeight: 26
    hoverEnabled: true
    opacity: enabled ? 1 : 0.45
    background: Rectangle {
        x: slider.leftPadding
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        width: slider.availableWidth
        height: 6
        radius: 3
        color: Theme.border
        Rectangle { width: slider.handle.x - parent.x + slider.handle.width / 2; height: parent.height; radius: 3; color: Theme.accent }
    }
    handle: Rectangle {
        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        implicitWidth: 16
        implicitHeight: 16
        radius: width / 2
        color: slider.pressed || slider.visualFocus ? Theme.text : Theme.accent
        border.width: 2
        border.color: Theme.background
        scale: slider.pressed ? 0.9 : slider.hovered || slider.visualFocus ? 1.18 : 1
        Behavior on scale { NumberAnimation { duration: 95; easing.type: Easing.OutCubic } }
    }
}
