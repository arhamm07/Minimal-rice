pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: calendar
    readonly property date today: new Date()
    property int monthOffset: 0
    readonly property date month: new Date(today.getFullYear(), today.getMonth() + monthOffset, 1)
    readonly property int startOffset: (month.getDay() + 6) % 7
    spacing: 8
    RowLayout {
        Layout.fillWidth: true
        FlatButton { text: "<"; onClicked: calendar.monthOffset-- }
        Text {
            Layout.fillWidth: true
            text: Qt.formatDateTime(calendar.month, "MMMM yyyy")
            horizontalAlignment: Text.AlignHCenter
            color: "#d4dbe2"
            font { family: "Noto Sans Mono"; pixelSize: 13 }
        }
        FlatButton { text: ">"; onClicked: calendar.monthOffset++ }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: 7
        columnSpacing: 2
        rowSpacing: 2
        Repeater {
            model: ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
            Text {
                required property string modelData
                text: modelData
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                color: "#82909e"
                font { family: "Noto Sans Mono"; pixelSize: 12 }
            }
        }
        Repeater {
            model: 42
            Rectangle {
                id: day
                required property int index
                readonly property date date: new Date(calendar.month.getFullYear(), calendar.month.getMonth(), index - calendar.startOffset + 1)
                readonly property bool inMonth: date.getMonth() === calendar.month.getMonth()
                readonly property bool isToday: date.toDateString() === calendar.today.toDateString()
                Layout.fillWidth: true
                implicitHeight: 30
                color: isToday ? "#35404b" : "transparent"
                Text {
                    anchors.centerIn: parent
                    text: day.date.getDate()
                    color: day.inMonth ? "#d4dbe2" : "#59636e"
                    font { family: "Noto Sans Mono"; pixelSize: 12 }
                }
            }
        }
    }
    FlatButton { text: "Today"; Layout.alignment: Qt.AlignHCenter; onClicked: calendar.monthOffset = 0 }
}
