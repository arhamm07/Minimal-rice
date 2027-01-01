pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

Slider {
    id: slider
    implicitHeight: 26
    hoverEnabled: true
    opacity: enabled ? 1 : 0.45
    readonly property int tickCount: track.tickCount
    readonly property int filledTicks: track.filledTicks

    background: TickTrack {
        id: track
        x: slider.leftPadding
        y: slider.topPadding
        width: slider.availableWidth
        height: slider.availableHeight
        position: slider.position
        mirrored: slider.mirrored
        tickHeight: slider.visualFocus || slider.hovered ? 12 : 10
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
