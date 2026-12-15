import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1280
    height: 720
    color: "#151b21"
    readonly property string mono: "JetBrainsMono Nerd Font"
    property bool authenticating: false
    property string errorMessage: ""
    property string pendingPower: ""
    property date now: new Date()
    Timer {
        running: true
        repeat: true
        interval: 60000 - root.now.getSeconds() * 1000 - root.now.getMilliseconds()
        onTriggered: root.now = new Date()
    }
    function login(): void {
        if (authenticating || !username.text.trim() || session.currentIndex < 0) return;
        pendingPower = "";
        authenticating = true;
        errorMessage = "";
        sddm.login(username.text.trim(), password.text, session.currentIndex);
    }
    Connections {
        target: sddm
        function onLoginFailed(): void {
            root.authenticating = false;
            password.clear();
            root.errorMessage = "Login failed";
            password.forceActiveFocus();
        }
        function onLoginSucceeded(): void { password.clear(); }
        function onInformationMessage(message): void { root.errorMessage = message; }
    }
    component Action: Button {
        id: button
        hoverEnabled: true
        padding: 8
        font { family: root.mono; pixelSize: 13 }
        contentItem: Text {
            text: button.text
            font: button.font
            color: button.activeFocus || button.hovered ? "#add7c7" : "#a6b5bf"
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 4
            color: button.activeFocus || button.hovered ? "#263e3c" : "transparent"
        }
    }
    Column {
        id: form
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -20
        width: Math.min(root.width-48, 320)
        spacing: 0
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: Qt.formatTime(root.now, "h:mm AP")
            color: "#add7c7"
            font { family: root.mono; pixelSize: 58; weight: Font.Light }
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: Qt.formatDate(root.now, "dddd, d MMMM")
            color: "#8d9da8"
            font { family: root.mono; pixelSize: 14 }
        }
        Item { width: 1; height: 26 }
        TextField {
            id: username
            width: parent.width
            height: 38
            text: userModel.lastUser
            placeholderText: "Username"
            Accessible.name: "Username"
            horizontalAlignment: Text.AlignHCenter
            selectByMouse: true
            enabled: !root.authenticating
            color: "#d3dce2"
            placeholderTextColor: "#8d9da8"
            font { family: root.mono; pixelSize: 16 }
            background: Rectangle { radius: 4; color: username.activeFocus || username.hovered ? "#1e2730" : "transparent" }
            onAccepted: password.forceActiveFocus()
            onTextEdited: { password.clear(); root.errorMessage = ""; }
        }
        Item { width: 1; height: 8 }
        Rectangle {
            width: parent.width
            height: 44
            radius: 5
            color: "#1e2730"
            border.color: password.activeFocus ? "#add7c7" : "#34434d"
            TextField {
                id: password
                anchors { left: parent.left; right: loginButton.left; top: parent.top; bottom: parent.bottom }
                leftPadding: 14
                background: null
                color: "#d3dce2"
                placeholderTextColor: "#8d9da8"
                placeholderText: root.authenticating ? "Signing in…" : "Password"
                Accessible.name: "Password"
                echoMode: TextInput.Password
                enabled: !root.authenticating
                font { family: root.mono; pixelSize: 14 }
                onAccepted: root.login()
                onTextEdited: root.errorMessage = ""
            }
            Action {
                id: loginButton
                anchors { right: parent.right; top: parent.top; bottom: parent.bottom; margins: 3 }
                width: 40
                text: "→"
                Accessible.name: "Sign in"
                font.pixelSize: 20
                enabled: !root.authenticating && username.text.trim() !== "" && session.currentIndex >= 0
                onClicked: root.login()
            }
        }
    }
    Text {
        anchors { top: form.bottom; topMargin: 12; horizontalCenter: form.horizontalCenter }
        width: form.width
        horizontalAlignment: Text.AlignHCenter
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        color: "#e2b48d"
        text: [root.errorMessage, keyboard.capsLock ? "Caps Lock on" : ""].filter(Boolean).join("  ·  ")
        font { family: root.mono; pixelSize: 13 }
    }
    RowLayout {
        anchors { left: parent.left; bottom: parent.bottom; right: parent.right; margins: 20 }
        enabled: !root.authenticating
        spacing: 6
        ComboBox {
            id: session
            Layout.preferredWidth: Math.min(300, root.width * 0.4)
            Layout.minimumWidth: 60
            model: sessionModel
            textRole: "name"
            currentIndex: Math.max(0, sessionModel.lastIndex)
            Accessible.name: "Session"
            font { family: root.mono; pixelSize: 13 }
            hoverEnabled: true
            indicator: Item {}
            background: Rectangle { radius: 4; color: session.activeFocus || session.hovered ? "#263e3c" : "transparent" }
            contentItem: Text {
                text: session.displayText + "  ▴"
                font: session.font
                color: session.activeFocus || session.hovered ? "#add7c7" : "#a6b5bf"
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }
            delegate: ItemDelegate {
                id: option
                required property int index
                width: session.width
                text: session.textAt(index)
                highlighted: session.highlightedIndex === index
                background: Rectangle { color: option.highlighted ? "#263e3c" : "#1e2730" }
                contentItem: Text { text: option.text; color: "#d3dce2"; font: session.font; elide: Text.ElideRight }
            }
            popup: Popup {
                y: -height - 4
                width: session.width
                padding: 1
                implicitHeight: Math.min(contentItem.implicitHeight+2, 180)
                background: Rectangle { color: "#1e2730"; border.color: "#34434d" }
                contentItem: ListView {
                    clip: true
                    implicitHeight: contentHeight
                    model: session.popup.visible ? session.delegateModel : null
                    currentIndex: session.highlightedIndex
                }
            }
        }
        Item { Layout.fillWidth: true }
        Action {
            text: root.pendingPower === "reboot" ? "Confirm restart" : "Restart"
            visible: sddm.canReboot && root.pendingPower !== "off"
            onClicked: { if (root.pendingPower === "reboot") sddm.reboot(); else root.pendingPower = "reboot"; }
        }
        Action {
            text: root.pendingPower === "off" ? "Confirm shutdown" : "Shut down"
            visible: sddm.canPowerOff && root.pendingPower !== "reboot"
            onClicked: { if (root.pendingPower === "off") sddm.powerOff(); else root.pendingPower = "off"; }
        }
        Action { visible: root.pendingPower !== ""; text: "Cancel"; onClicked: root.pendingPower = "" }
    }
    Component.onCompleted: { if (username.text !== "") password.forceActiveFocus(); else username.forceActiveFocus(); }
}
