pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ColumnLayout {
    id: menu
    required property var services
    property string pendingAction: ""
    property string message: ""
    readonly property var pending: actions.find(a => a.name === pendingAction)
    readonly property var actions: [
        { name: "Lock", label: "Lock", icon: "\uf023", shortcut: "Super L" },
        { name: "Logout", label: "Log out", icon: "\uf08b", shortcut: "Super M" },
        { name: "Reboot", label: "Restart", icon: "\uf021", shortcut: "" },
        { name: "Shutdown", label: "Shut down", icon: "\uf011", shortcut: "" }
    ]
    spacing: 2
    function request(action: string): bool {
        if (!["Logout", "Reboot", "Shutdown"].includes(action) || command.running) return false;
        message = "";
        pendingAction = action;
        cancelButton.forceActiveFocus();
        return true;
    }
    function cancel(): void {
        const index = actions.findIndex(a => a.name === pendingAction);
        pendingAction = "";
        rows.itemAt(Math.max(0, index))?.forceActiveFocus();
    }
    function confirm(): void {
        if (command.running) return;
        const commands = {Logout:[Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/logout.sh"], Reboot:["systemctl","reboot"], Shutdown:["systemctl","poweroff"]};
        if (!commands[pendingAction]) return;
        command.command = commands[pendingAction];
        command.running = true;
    }
    Process {
        id: command
        onExited: (code, status) => {
            if (code !== 0) menu.message = "Action failed.";
            menu.cancel();
        }
    }
    Repeater {
        id: rows
        model: menu.actions
        delegate: Rectangle {
            id: row
            required property int index
            required property var modelData
            Layout.fillWidth: true
            Layout.topMargin: index === 2 ? 9 : 0
            implicitHeight: 38
            radius: 4
            visible: menu.pendingAction === ""
            activeFocusOnTab: true
            focus: index === 0
            color: activeFocus ? Theme.selected : hit.containsMouse ? Theme.hover : "transparent"
            Accessible.role: Accessible.Button
            Accessible.name: modelData.label
            Accessible.onPressAction: activate()
            function activate(): void {
                if (modelData.name === "Lock") {
                    Quickshell.execDetached([Quickshell.env("HOME") + "/.local/bin/minimal-lock"]);
                    menu.services.closePopup();
                } else menu.request(modelData.name);
            }
            Keys.onDownPressed: rows.itemAt((index+1) % rows.count).forceActiveFocus()
            Keys.onUpPressed: rows.itemAt((index+rows.count-1) % rows.count).forceActiveFocus()
            Keys.onReturnPressed: event => { if (!event.isAutoRepeat) activate(); }
            Keys.onEnterPressed: event => { if (!event.isAutoRepeat) activate(); }
            Keys.onSpacePressed: event => { if (!event.isAutoRepeat) activate(); }
            Rectangle { visible: row.index === 2; y: -6; width: parent.width; height: 1; color: Theme.border }
            RowLayout {
                anchors { fill: parent; leftMargin: 9; rightMargin: 9 }
                spacing: 10
                Text {
                    Layout.preferredWidth: 16
                    horizontalAlignment: Text.AlignHCenter
                    text: row.modelData.icon
                    color: row.activeFocus || hit.containsMouse ? Theme.accent : Theme.muted
                    font { family: Theme.iconFont; pixelSize: Theme.iconSize }
                }
                Text {
                    Layout.fillWidth: true
                    text: row.modelData.label
                    color: row.activeFocus ? Theme.accent : Theme.text
                    font { family: Theme.font; pixelSize: Theme.labelSize }
                }
                Rectangle {
                    implicitWidth: 7; implicitHeight: 7; radius: 4
                    color: row.activeFocus ? Theme.accent : "transparent"
                }
                Text { text: row.modelData.shortcut; color: Theme.muted; font { family: Theme.font; pixelSize: Theme.smallSize } }
            }
            MouseArea { id: hit; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: row.activate() }
        }
    }
    ColumnLayout {
        visible: menu.pendingAction !== ""
        Layout.fillWidth: true
        Layout.leftMargin: 6
        Layout.rightMargin: 6
        Layout.bottomMargin: 6
        spacing: 12
        RowLayout {
            Layout.topMargin: 8
            spacing: 10
            Text {
                text: menu.pending?.icon ?? ""
                color: Theme.accent
                font { family: Theme.iconFont; pixelSize: 18 }
            }
            Text {
                text: (menu.pending?.label ?? "") + "?"
                font { family: Theme.font; pixelSize: Theme.headingSize; weight: Font.DemiBold }
                color: Theme.text
            }
        }
        Text { text: "Unsaved work may be lost."; color: Theme.muted; font { family: Theme.font; pixelSize: Theme.fontSize } }
        RowLayout {
            Layout.fillWidth: true
            enabled: !command.running
            FlatButton { id: cancelButton; text: "Cancel"; onClicked: menu.cancel() }
            Item { Layout.fillWidth: true }
            FlatButton {
                text: menu.pending?.label ?? ""
                background: Rectangle {
                    radius: 6
                    color: parent.hovered || parent.down ? Theme.hover : Theme.selected
                    border.color: parent.visualFocus ? Theme.accent : "transparent"
                }
                onClicked: menu.confirm()
            }
        }
    }
    Text { visible: menu.message !== ""; text: menu.message; color: Theme.warning; font { family: Theme.font; pixelSize: Theme.fontSize } }
}
