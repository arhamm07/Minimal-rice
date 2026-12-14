import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: root
    width:1280;height:720
    color:"#151b21"
    readonly property string mono:"Noto Sans Mono"
    property bool authenticating:false
    property string errorMessage:""
    property string pendingPower:""
    property date now:new Date()
    Timer {interval:60000;running:true;repeat:true;onTriggered:root.now=new Date()}
    function login():void {
        if(authenticating || username.text.trim()==="" || session.currentIndex<0)return;
        authenticating=true;errorMessage="";
        sddm.login(username.text.trim(),password.text,session.currentIndex);
    }
    Connections {
        target:sddm
        function onLoginFailed():void {root.authenticating=false;password.text="";root.errorMessage="Unable to sign in. Check your password.";password.forceActiveFocus();}
        function onLoginSucceeded():void {password.text="";}
        function onInformationMessage(message):void {root.errorMessage=message;}
    }
    component Caption:Text {color:"#8d9da8";font {family:root.mono;pixelSize:11;letterSpacing:1.4} }
    component Field:TextField {
        padding:14;color:"#d3dce2";placeholderTextColor:"#8d9da8";selectByMouse:true
        font {family:root.mono;pixelSize:14}
        background:Rectangle {radius:8;color:"#151b21";border.width:1;border.color:parent.activeFocus ? "#add7c7" : "#34434d"}
    }
    component Action:Button {
        id:button
        padding:12;font {family:root.mono;pixelSize:12}
        contentItem:Text {text:button.text;font:button.font;color:button.enabled ? "#d3dce2" : "#8d9da8";horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
        background:Rectangle {radius:8;color:button.hovered || button.activeFocus ? "#2a3741" : "#263e3c";border.width:button.activeFocus ? 1 : 0;border.color:"#add7c7"}
    }
    // Static geometry instead of video, blur, shader effects, or animated wallpaper.
    Rectangle {width:Math.min(root.width*0.43,520);height:width;radius:width/2;x:-width*.48;y:root.height-height*.55;color:"#1a292d"}
    Rectangle {width:280;height:280;radius:140;x:root.width-170;y:-120;color:"#1c2c2c";border.width:1;border.color:"#34434d"}
    RowLayout {
        anchors {left:parent.left;right:parent.right;top:parent.top;margins:36}
        Caption {text:"MINIMAL / SLATE";color:"#add7c7"}
        Item {Layout.fillWidth:true}
        Caption {text:sddm.hostName}
    }
    RowLayout {
        anchors.centerIn:parent
        width:Math.min(parent.width-64,940)
        spacing:70
        ColumnLayout {
            visible:root.width>=900
            Layout.fillWidth:true
            spacing:16
            Rectangle {width:42;height:3;radius:1;color:"#add7c7"}
            Text {text:Qt.formatDateTime(root.now,"HH:mm");color:"#add7c7";font {family:root.mono;pixelSize:70;weight:Font.Light}}
            Caption {text:Qt.formatDateTime(root.now,"dddd, d MMMM").toUpperCase()}
            Text {text:"A quieter workspace.";color:"#d3dce2";font {family:root.mono;pixelSize:20}}
            Text {text:"Less noise. More focus.";color:"#8d9da8";font {family:root.mono;pixelSize:12}}
        }
        Rectangle {
            Layout.preferredWidth:380
            Layout.alignment:Qt.AlignHCenter
            implicitHeight:form.implicitHeight+56
            radius:18;color:"#1e2730";border.width:1;border.color:"#34434d"
            ColumnLayout {
                id:form
                anchors {left:parent.left;right:parent.right;top:parent.top;margins:28}
                spacing:14
                Caption {text:"WELCOME BACK";color:"#add7c7"}
                Text {text:"Sign in";color:"#d3dce2";font {family:root.mono;pixelSize:27}}
                Caption {text:"USER";Layout.topMargin:8}
                Field {id:username;Layout.fillWidth:true;text:userModel.lastUser;placeholderText:"Username";enabled:!root.authenticating;onAccepted:password.forceActiveFocus()}
                Caption {text:"PASSWORD"}
                Field {id:password;Layout.fillWidth:true;placeholderText:"Password";echoMode:TextInput.Password;enabled:!root.authenticating;onAccepted:root.login()}
                Caption {text:"SESSION"}
                ComboBox {
                    id:session
                    Layout.fillWidth:true
                    model:sessionModel
                    textRole:"name"
                    currentIndex:Math.max(0,sessionModel.lastIndex)
                    enabled:!root.authenticating
                    font {family:root.mono;pixelSize:12}
                    background:Rectangle {radius:8;color:"#151b21";border.color:session.activeFocus ? "#add7c7" : "#34434d"}
                    contentItem:Text {leftPadding:12;rightPadding:24;text:session.displayText;color:"#d3dce2";font:session.font;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight}
                    delegate:ItemDelegate {
                        id:option
                        required property int index
                        width:session.width
                        text:session.textAt(index)
                        background:Rectangle {color:option.highlighted ? "#263e3c" : "#1e2730"}
                        contentItem:Text {text:option.text;color:"#d3dce2";font:session.font}
                        highlighted:session.highlightedIndex===index
                    }
                    popup:Popup {
                        y:session.height;width:session.width;padding:1;implicitHeight:Math.min(contentItem.implicitHeight+2,180)
                        background:Rectangle {radius:6;color:"#1e2730";border.color:"#34434d"}
                        contentItem:ListView {clip:true;implicitHeight:contentHeight;model:session.popup.visible ? session.delegateModel : null;currentIndex:session.highlightedIndex}
                    }
                }
                Text {Layout.fillWidth:true;visible:root.errorMessage!=="";text:root.errorMessage;wrapMode:Text.Wrap;color:"#e2b48d";font {family:root.mono;pixelSize:11}}
                Action {Layout.fillWidth:true;Layout.topMargin:6;text:root.authenticating ? "Signing in…" : "Enter workspace  →";enabled:!root.authenticating && username.text.trim()!=="" && session.currentIndex>=0;onClicked:root.login()}
            }
        }
    }
    RowLayout {
        anchors {bottom:parent.bottom;left:parent.left;right:parent.right;margins:30}
        Caption {text:keyboard.capsLock ? "CAPS LOCK ON" : "READY WHEN YOU ARE";color:keyboard.capsLock ? "#e2b48d" : "#8d9da8"}
        Item {Layout.fillWidth:true}
        Action {text:root.pendingPower==="reboot" ? "Confirm restart" : "Restart";visible:sddm.canReboot;onClicked: {if(root.pendingPower==="reboot")sddm.reboot();else root.pendingPower="reboot";} }
        Action {text:root.pendingPower==="off" ? "Confirm shutdown" : "Shut down";visible:sddm.canPowerOff;onClicked: {if(root.pendingPower==="off")sddm.powerOff();else root.pendingPower="off";} }
        Action {visible:root.pendingPower!=="";text:"Cancel";onClicked:root.pendingPower=""}
    }
    Component.onCompleted: {if(username.text!=="")password.forceActiveFocus();else username.forceActiveFocus();}
}
