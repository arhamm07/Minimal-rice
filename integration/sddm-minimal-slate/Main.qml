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
    readonly property real uiScale: Math.max(0.65, Math.min(width / 1920, height / 1080))
    readonly property color surface: dynamicColors ? "#0d0d0d" : "#1e2730"
    readonly property color borderColor: dynamicColors ? "#262626" : "#34434d"
    readonly property color selected: dynamicColors ? Qt.rgba(accent.r * .21, accent.g * .21, accent.b * .21, 1) : "#263e3c"
    readonly property color muted: dynamicColors ? "#aaa6a2" : "#8d9da8"
    readonly property color foreground: dynamicColors ? "#f3eee8" : "#d3dce2"
    color: "#000000"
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
    // The black image lets the accent through its transparent engraving.
    Rectangle {
        anchors.fill: parent
        color: root.accent
        visible: ridge.status === Image.Ready
        Image {
            id: ridge
            anchors.fill: parent
            source: "ridgeline.png"
            fillMode: Image.PreserveAspectCrop
            verticalAlignment: Image.AlignBottom
        }
    }
    component Action: Button {
        id: button
        hoverEnabled: true
        palette.buttonText: root.foreground
        padding: 8 * root.uiScale
        font { family: root.mono; pixelSize: Math.max(13, 19 * root.uiScale) }
        contentItem: Text {
            text: button.text
            font: button.font
            color: button.activeFocus || button.hovered ? root.accent : button.palette.buttonText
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
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.height * 262 / 1080
        width: Math.min(root.width - 48, Math.max(275, 369 * root.uiScale))
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatDate(root.now, "dddd, d MMMM")
            color: root.accent
            font { family: root.mono; pixelSize: 24 * root.uiScale }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: digits.font.pixelSize * 0.14
            Text {
                id: digits
                text: Qt.formatTime(root.now, "h:mm AP").split(" ")[0]
                color: "#ffffff"
                font {
                    family: root.mono
                    pixelSize: 120 * root.uiScale
                    weight: Font.Medium
                    letterSpacing: -6 * root.uiScale
                }
            }
            Text {
                anchors.baseline: digits.baseline
                text: Qt.formatTime(root.now, "AP")
                color: root.accent
                font { family: root.mono; pixelSize: 36 * root.uiScale }
            }
        }
        Item { width: 1; height: 50 * root.uiScale }
        TextField {
            id: username
            width: parent.width
            height: 38 * root.uiScale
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
            font { family: root.mono; pixelSize: 23 * root.uiScale }
            background: Rectangle { radius: 7; color: username.activeFocus || username.hovered ? root.surface : "transparent" }
            onAccepted: password.forceActiveFocus()
            onTextEdited: { password.clear(); root.errorMessage = ""; }
        }
        Item { width: 1; height: 16 * root.uiScale }
        Rectangle {
            width: parent.width
            height: 62 * root.uiScale
            radius: 10
            color: root.surface
            border.color: password.activeFocus ? Qt.darker(root.accent, 1.6) : root.borderColor
            Text {
                anchors { left: parent.left; leftMargin: 20 * root.uiScale; verticalCenter: parent.verticalCenter }
                text: "\uf023"
                color: root.accent
                font { family: root.mono; pixelSize: 21 * root.uiScale }
            }
            TextField {
                id: password
                anchors { left: parent.left; right: loginButton.left; top: parent.top; bottom: parent.bottom }
                leftPadding: 57 * root.uiScale
                background: null
                color: root.foreground
                selectionColor: root.accent
                selectedTextColor: "#000000"
                placeholderTextColor: root.muted
                placeholderText: root.authenticating ? "Signing in…" : "Password"
                Accessible.name: "Password"
                echoMode: TextInput.Password
                enabled: !root.authenticating
                font { family: root.mono; pixelSize: 19 * root.uiScale }
                onAccepted: root.login()
                onTextEdited: root.errorMessage = ""
            }
            Action {
                id: loginButton
                anchors { right: parent.right; top: parent.top; bottom: parent.bottom; margins: 3 }
                width: 50 * root.uiScale
                text: "→"
                Accessible.name: "Sign in"
                font.pixelSize: 28 * root.uiScale
                palette.buttonText: root.accent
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
        font { family: root.mono; pixelSize: Math.max(13, 19 * root.uiScale) }
    }
    RowLayout {
        anchors { left: parent.left; bottom: parent.bottom; right: parent.right; margins: 46 * root.uiScale }
        enabled: !root.authenticating
        spacing: 15 * root.uiScale
        ComboBox {
            id: session
            Layout.preferredWidth: Math.min(300, root.width * 0.4)
            Layout.minimumWidth: 60
            model: sessionModel
            textRole: "name"
            currentIndex: Math.max(0, sessionModel.lastIndex)
            Accessible.name: "Session"
            font { family: root.mono; pixelSize: Math.max(13, 19 * root.uiScale) }
            hoverEnabled: true
            indicator: Item {}
            background: Rectangle { radius: 7; color: session.activeFocus || session.hovered ? root.selected : "transparent" }
            contentItem: Text {
                text: session.displayText + "  ▴"
                font: session.font
                color: session.activeFocus || session.hovered ? root.accent : root.foreground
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
