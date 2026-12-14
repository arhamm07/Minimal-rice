pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland

PanelWindow {
    id: panel
    required property var services
    required property string mode
    readonly property bool contentLoaded: content.status === Loader.Ready
    readonly property var details: !content.item ? ({}) : mode === "controls" ? content.item.diagnostics
        : mode === "power" ? ({pendingAction: content.item.pendingAction})
        : mode === "calendar" ? ({monthOffset: content.item.monthOffset, month: Qt.formatDateTime(content.item.month, "yyyy-MM")}) : ({})
    function requestPower(action: string): bool {
        return mode === "power" && content.item ? content.item.request(action) : false;
    }
    function cancelPower(): void { if (mode === "power" && content.item) content.item.cancel(); }
    function changeMonth(delta: int): void { if (mode === "calendar" && content.item) content.item.monthOffset += delta; }
    anchors { top: true; right: true }
    margins { top: 34; right: 8 }
    implicitWidth: Math.min(380, screen ? screen.width - 16 : 380)
    implicitHeight: Math.min(body.implicitHeight + 24, screen ? screen.height - 50 : 650)
    exclusionMode: ExclusionMode.Ignore
    focusable: true
    color: "#17191c"
    visible: true

    HyprlandFocusGrab {
        windows: [panel]
        active: panel.visible
        onCleared: panel.services.closePopup()
    }
    FocusScope {
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: panel.services.closePopup()
        ColumnLayout {
            id: body
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: panel.mode === "controls" ? "Quick controls" : panel.mode === "calendar" ? "Calendar" : "Session"
                    color: "#d4dbe2"
                    font { family: "Noto Sans Mono"; pixelSize: 14 }
                }
                FlatButton { text: "Close"; onClicked: panel.services.closePopup() }
            }
            Loader {
                id: content
                Layout.fillWidth: true
                sourceComponent: panel.mode === "controls" ? controls : panel.mode === "calendar" ? calendar : power
            }
        }
    }
    Component { id: controls; QuickControls { services: panel.services } }
    Component { id: calendar; CalendarView {} }
    Component { id: power; PowerMenu { services: panel.services } }
}
