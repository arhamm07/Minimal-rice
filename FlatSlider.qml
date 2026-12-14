pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import "Theme.js" as Theme

Slider {
    id: slider
    implicitHeight: 26
    background: Rectangle {
        x: slider.leftPadding
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        width: slider.availableWidth
        height: 3
        radius: 2
        color: Theme.border
        Rectangle { width: slider.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.accent }
    }
    handle: Rectangle {
        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        implicitWidth: 10
        implicitHeight: 16
        radius: 3
        color: slider.pressed ? Theme.text : Theme.accent
        border.width: slider.activeFocus ? 1 : 0
        border.color: Theme.text
    }
}
