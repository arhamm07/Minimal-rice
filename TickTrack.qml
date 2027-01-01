pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: track
    required property real position
    property bool mirrored: false
    property int tickHeight: 10
    readonly property int tickCount: Math.max(2, Math.min(48, Math.round(width / 9)))
    readonly property int filledTicks: Math.round(Math.max(0, Math.min(1, position)) * tickCount)
    Repeater {
        model: track.tickCount
        Rectangle {
            required property int index
            width: 2
            height: track.tickHeight
            y: Math.round((track.height - height) / 2)
            x: Math.round((track.width - width) * index / (track.tickCount - 1))
            readonly property int level: track.mirrored ? track.tickCount - 1 - index : index
            color: level < track.filledTicks ? Theme.accent : Theme.muted
            opacity: level < track.filledTicks ? 1 : 0.48
        }
    }
}
