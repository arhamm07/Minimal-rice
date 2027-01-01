pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Slider {
    id: slider
    implicitHeight: 26
    hoverEnabled: true
    opacity: enabled ? 1 : 0.45
    readonly property int tickCount: Math.max(2, Math.min(48, Math.round(availableWidth / 9)))
    readonly property int filledTicks: Math.round(position * tickCount)

    background: Item {
        id: track
        x: slider.leftPadding
        y: slider.topPadding
        width: slider.availableWidth
        height: slider.availableHeight
        Repeater {
            model: slider.tickCount
            Rectangle {
                required property int index
                width: 2
                height: slider.visualFocus || slider.hovered ? 12 : 10
                y: Math.round((track.height - height) / 2)
                x: Math.round((track.width - width) * index / (slider.tickCount - 1))
                readonly property int level: slider.mirrored ? slider.tickCount - 1 - index : index
                color: level < slider.filledTicks ? Theme.accent : Theme.muted
                opacity: level < slider.filledTicks ? 1 : 0.48
            }
        }
    }
    handle: Rectangle {
        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
        y: slider.topPadding + slider.availableHeight / 2 - height / 2
        implicitWidth: 4
        implicitHeight: 16
        radius: 1
        color: Theme.text
        opacity: slider.pressed || slider.visualFocus || slider.hovered ? 1 : 0
    }
}
