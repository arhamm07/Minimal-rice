pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: calendar
    required property var planner
    readonly property date today: planner.now
    property string selectedDay: ""
    readonly property var results: selectedDay === Qt.formatDate(today, "yyyy-MM-dd") ? (planner.tasks ?? []) : (planner.state?.history[selectedDay] ?? [])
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
            font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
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
                implicitHeight: 34
                radius: 4
                readonly property string key: Qt.formatDate(date, "yyyy-MM-dd")
                readonly property var tasks: isToday ? (calendar.planner.tasks ?? []) : (calendar.planner.state?.history[key] ?? [])
                readonly property bool recorded: tasks.length > 0
                readonly property int completed: tasks.filter(t => t.done).length
                color: isToday ? Theme.accent : key === calendar.selectedDay ? Theme.selected : hover.hovered ? Theme.hover : "transparent"
                border.color: key === calendar.selectedDay ? Theme.accent : "transparent"
                HoverHandler { id: hover; enabled: day.recorded; cursorShape: Qt.PointingHandCursor }
                Rectangle {
                    visible: day.recorded
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 4 }
                    width: 22; height: 3; radius: 1.5
                    color: day.isToday ? "#40000000" : Theme.border
                    Rectangle {
                        width: day.recorded ? parent.width * day.completed / day.tasks.length : 0
                        height: parent.height
                        radius: 1.5
                        color: day.isToday ? "#000000" : Theme.accent
                    }
                }
                TapHandler {
                    enabled: day.recorded
                    onTapped: calendar.selectedDay = calendar.selectedDay === day.key ? "" : day.key
                }
                Text {
                    anchors.centerIn: parent
                    text: day.date.getDate()
                    color: day.isToday ? "#000000" : day.inMonth ? Theme.text : Theme.muted
                    font { family: Theme.font; pixelSize: Theme.fontSize }
                }
            }
        }
    }
    FlatButton {
        text: calendar.monthOffset === 0 ? "Today   " + calendar.planner.completed + "/" + calendar.planner.tasks.length + " done" : "Back to today"
        Layout.alignment: Qt.AlignHCenter
        onClicked: { calendar.monthOffset = 0; calendar.selectedDay = Qt.formatDate(calendar.today, "yyyy-MM-dd") }
    }
    Text {
        visible: calendar.results.length > 0
        text: calendar.selectedDay + "   " + calendar.results.filter(t => t.done).length + "/" + calendar.results.length + " done"
        color: Theme.accent
        font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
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
