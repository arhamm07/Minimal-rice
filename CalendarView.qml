pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import "Theme.js" as Theme

ColumnLayout {
    id: calendar
    required property var planner
    readonly property date today: planner.now
    property string selectedDay: ""
    readonly property var results: planner.state?.history[selectedDay] ?? []
    onMonthOffsetChanged: selectedDay = ""
    property int monthOffset: 0
    readonly property date month: new Date(today.getFullYear(), today.getMonth() + monthOffset, 1)
    readonly property int startOffset: (month.getDay() + 6) % 7
    spacing: 8
    RowLayout {
        Layout.fillWidth: true
        FlatButton { text: "‹"; Accessible.name: "Previous month"; onClicked: calendar.monthOffset-- }
        Text {
            Layout.fillWidth: true
            text: Qt.formatDateTime(calendar.month, "MMMM yyyy")
            horizontalAlignment: Text.AlignHCenter
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.labelSize }
        }
        FlatButton { text: "›"; Accessible.name: "Next month"; onClicked: calendar.monthOffset++ }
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
                color: Theme.muted
                font { family: Theme.font; pixelSize: Theme.fontSize }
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
                radius: 4
                readonly property string key: Qt.formatDate(date, "yyyy-MM-dd")
                readonly property bool recorded: !!calendar.planner.state?.history[key]
                color: isToday || key === calendar.selectedDay ? Theme.selected : "transparent"
                Rectangle {
                    visible: day.recorded
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 2 }
                    width: 4; height: 4; radius: 2; color: Theme.accent
                }
                TapHandler {
                    enabled: day.recorded
                    onTapped: calendar.selectedDay = calendar.selectedDay === day.key ? "" : day.key
                }
                Text {
                    anchors.centerIn: parent
                    text: day.date.getDate()
                    color: day.inMonth ? Theme.text : Theme.muted
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
            }
        }
    }
    FlatButton { text: "Today"; Layout.alignment: Qt.AlignHCenter; onClicked: { calendar.monthOffset = 0; calendar.selectedDay = "" } }
    Text {
        visible: calendar.results.length > 0
        text: calendar.selectedDay + "   " + calendar.results.filter(t => t.done).length + "/" + calendar.results.length + " done"
        color: Theme.accent
        font { family: Theme.font; pixelSize: Theme.labelSize }
    }
    Repeater {
        model: calendar.results
        Text {
            required property var modelData
            Layout.fillWidth: true
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            text: (modelData.done ? "✓ " : "· ") + modelData.title
            color: modelData.done ? Theme.accent : Theme.text
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
}
