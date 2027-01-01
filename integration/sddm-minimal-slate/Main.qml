import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1280
    height: 720
    // Only the color token is configurable. Keep Sage as the recovery theme.
    readonly property string token: config.stringValue("MinimalAccent")
    readonly property bool dynamicColors: /^[a-f0-9]{6}$/.test(token)
    readonly property color accent: dynamicColors ? "#" + token : "#add7c7"
    readonly property color backgroundColor: dynamicColors ? "#000000" : "#151b21"
    readonly property color surface: dynamicColors ? "#0d0d0d" : "#1e2730"
    readonly property color borderColor: dynamicColors ? "#262626" : "#34434d"
    readonly property color selected: dynamicColors ? Qt.rgba(accent.r * .21, accent.g * .21, accent.b * .21, 1) : "#263e3c"
    readonly property color muted: dynamicColors ? "#999999" : "#8d9da8"
    readonly property color secondary: dynamicColors ? "#bbbbbb" : "#a6b5bf"
    readonly property color foreground: dynamicColors ? "#e5e5e5" : "#d3dce2"
    color: root.backgroundColor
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
            color: button.activeFocus || button.hovered ? root.accent : root.secondary
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 7
            color: button.activeFocus || button.hovered ? root.selected : "transparent"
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
            text: "●  " + Qt.formatTime(root.now, "h:mm AP")
            color: root.accent
            font { family: root.mono; pixelSize: 48 }
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: Qt.formatDate(root.now, "dddd, d MMMM")
            color: root.muted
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
            color: root.foreground
            selectionColor: root.accent
            selectedTextColor: "#000000"
            placeholderTextColor: root.muted
            font { family: root.mono; pixelSize: 16 }
            background: Rectangle { radius: 7; color: username.activeFocus || username.hovered ? root.surface : "transparent" }
            onAccepted: password.forceActiveFocus()
            onTextEdited: { password.clear(); root.errorMessage = ""; }
        }
        Item { width: 1; height: 8 }
        Rectangle {
            width: parent.width
            height: 48
            radius: 10
            color: root.surface
            border.color: password.activeFocus ? root.accent : root.borderColor
            TextField {
                id: password
                anchors { left: parent.left; right: loginButton.left; top: parent.top; bottom: parent.bottom }
                leftPadding: 14
                background: null
                color: root.foreground
                selectionColor: root.accent
                selectedTextColor: "#000000"
                placeholderTextColor: root.muted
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
            background: Rectangle { radius: 7; color: session.activeFocus || session.hovered ? root.selected : "transparent" }
            contentItem: Text {
                text: session.displayText + "  ▴"
                font: session.font
                color: session.activeFocus || session.hovered ? root.accent : root.secondary
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }
            delegate: ItemDelegate {
                id: option
                required property int index
                width: session.width
                text: session.textAt(index)
                highlighted: session.highlightedIndex === index
                background: Rectangle { color: option.highlighted ? root.selected : root.surface }
                contentItem: Text { text: option.text; color: root.foreground; font: session.font; elide: Text.ElideRight }
            }
            popup: Popup {
                y: -height - 4
                width: session.width
                padding: 1
                implicitHeight: Math.min(contentItem.implicitHeight+2, 180)
                background: Rectangle { color: root.surface; border.color: root.borderColor }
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
