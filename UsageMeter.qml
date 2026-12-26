import QtQuick
import QtQuick.Layouts

Text {
    font { family: Theme.font; pixelSize: Theme.fontSize }
    textFormat: Text.PlainText
    id: metric
    required property real fraction
    required property bool primary
    Layout.preferredWidth: 84
    horizontalAlignment: Text.AlignRight
    bottomPadding: 6
    color: primary ? Theme.accent : Theme.text
    Rectangle {
        visible: metric.fraction >= 0
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 3
        radius: 1.5
        color: Theme.border
        Rectangle {
            width: parent.width * Math.max(0, Math.min(1, metric.fraction))
            height: parent.height
            radius: parent.radius
            color: metric.primary ? Theme.accent : Theme.muted
        }
    }
}
