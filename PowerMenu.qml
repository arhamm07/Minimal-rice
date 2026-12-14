pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import "Theme.js" as Theme

ColumnLayout {
    id: menu
    required property var services
    property string pendingAction: ""
    property string message: ""
    spacing: 8
    function request(action: string): bool {
        if (!["Logout", "Reboot", "Shutdown"].includes(action)) return false;
        pendingAction = action;
        Qt.callLater(() => cancelButton.forceActiveFocus());
        return true;
    }
    function cancel(): void { pendingAction = ""; }
    // Executed only by the confirmation button, never by opening this menu.
    function confirm(): void {
        if (command.running) return;
        const commands = {
            "Logout": ["hyprctl", "dispatch", "hl.dsp.exit()"],
            "Reboot": ["systemctl", "reboot"],
            "Shutdown": ["systemctl", "poweroff"]
        };
        if (!commands[pendingAction]) return;
        command.command = commands[pendingAction];
        pendingAction = "";
        command.running = true;
    }
    Process {
        id: command
        onExited: (code, status) => { if (code !== 0) menu.message = "Action failed or was denied by the system."; }
    }
    FlatButton {
        Layout.fillWidth: true
        text: "Lock screen"
        visible: menu.pendingAction === ""
        onClicked: { Quickshell.execDetached(["hyprlock", "-c", "/usr/share/hypr/hyprlock.conf"]); menu.services.closePopup(); }
    }
    Repeater {
        model: ["Logout", "Reboot", "Shutdown"]
        FlatButton {
            required property string modelData
            Layout.fillWidth: true
            visible: menu.pendingAction === ""
            text: modelData
            onClicked: menu.request(modelData)
        }
    }
    Text {
        visible: menu.pendingAction !== ""
        Layout.fillWidth: true
        text: menu.pendingAction + "? Save your work first."
        wrapMode: Text.Wrap
        color: Theme.warning
        font { family: Theme.font; pixelSize: 12 }
    }
    RowLayout {
        visible: menu.pendingAction !== ""
        FlatButton { id: cancelButton; text: "Cancel"; onClicked: menu.cancel() }
        FlatButton { text: "Confirm " + menu.pendingAction; enabled: !command.running; onClicked: menu.confirm() }
    }
    Text {
        visible: menu.message !== ""
        text: menu.message
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.warning
        font { family: Theme.font; pixelSize: 12 }
    }
}
