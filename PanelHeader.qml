import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: header
    required property string icon
    required property string title
    signal closeRequested()
    spacing: 10
    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        Text {
            Layout.preferredWidth: 20
            horizontalAlignment: Text.AlignHCenter
            text: header.icon
            color: Theme.accent
            font { family: Theme.iconFont; pixelSize: 17 }
        }
        Text {
            id: caption
            Layout.fillWidth: true
            text: header.title
            elide: Text.ElideRight
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.headingSize; weight: Font.DemiBold }
        }
        // Draw only when the header has room. No animation or wallpaper reads.
        Canvas {
            Layout.preferredWidth: 114
            Layout.preferredHeight: 26
            visible: header.width > caption.implicitWidth + 210
            readonly property color ink: Theme.accent
            onInkChanged: requestPaint()
            onPaint: {
                const pen = getContext("2d")
                pen.clearRect(0, 0, width, height)
                pen.fillStyle = ink
                pen.globalAlpha = 0.21
                pen.beginPath()
                pen.moveTo(0, 24)
                for (const [x,y] of [[17,19],[24,20],[43,11],[50,14],[69,3],[80,10],[87,9],[106,20],[114,24]])
                    pen.lineTo(x, y)
                pen.fill()
                pen.globalAlpha = 0.55
                pen.beginPath()
                pen.moveTo(20,24)
                for (const [x,y] of [[45,18],[54,19],[69,11],[73,13],[79,12],[98,22],[114,24]])
                    pen.lineTo(x,y)
                pen.fill()
                for (const x of [88,96,104]) {
                    const top = x === 96 ? 6 : 12
                    pen.beginPath()
                    pen.moveTo(x,top)
                    pen.lineTo(x-5,24)
                    pen.lineTo(x+5,24)
                    pen.fill()
                }
            }
        }
        FlatButton { text: "\uf00d"; Accessible.name: "Close"; padding: 3; implicitWidth: 28; implicitHeight: 28; onClicked: header.closeRequested() }
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: Theme.border
        Rectangle { width: 20; height: 1; color: Theme.accent }
    }
}
