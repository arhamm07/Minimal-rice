pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import "Theme.js" as Theme

ColumnLayout {
    id: menu
    required property var services
    property string pendingAction:""
    property string message:""
    spacing:14
    function request(action:string):bool {
        if (!["Logout","Reboot","Shutdown"].includes(action)) return false;
        pendingAction=action;Qt.callLater(() => cancelButton.forceActiveFocus());return true;
    }
    function cancel():void {pendingAction="";}
    function confirm():void {
        if(command.running)return;
        const commands={"Logout":["hyprctl","dispatch","hl.dsp.exit()"],"Reboot":["systemctl","reboot"],"Shutdown":["systemctl","poweroff"]};
        if(!commands[pendingAction])return;
        command.command=commands[pendingAction];pendingAction="";command.running=true;
    }
    Process {id:command;onExited:(code,status)=> {if(code!==0)menu.message="The system denied this action.";} }
    RowLayout {
        Layout.fillWidth:true
        spacing:12
        Rectangle {
            width:46;height:46;radius:23;color:Theme.selected
            Text {anchors.centerIn:parent;text:"\uf007";color:Theme.accent;font {family:Theme.iconFont;pixelSize:20} }
        }
        ColumnLayout {
            Layout.fillWidth:true;spacing:3
            Text {text:Quickshell.env("USER");color:Theme.text;font {family:Theme.font;pixelSize:17} }
            Text {text:"Take a break. Pick up where you left off.";color:Theme.muted;font {family:Theme.font;pixelSize:10} }
        }
    }
    GridLayout {
        visible:menu.pendingAction===""
        Layout.fillWidth:true;columns:2;columnSpacing:10;rowSpacing:10
        Repeater {
            model:[{name:"Lock",icon:"\uf023",detail:"Keep everything open"},{name:"Logout",icon:"\uf08b",detail:"End this session"},{name:"Reboot",icon:"\uf021",detail:"A fresh start"},{name:"Shutdown",icon:"\uf011",detail:"Power down safely"}]
            delegate:Rectangle {
                id:tile
                required property var modelData
                Layout.fillWidth:true;implicitHeight:100;radius:9
                color:hit.containsMouse || activeFocus ? Theme.hover : Theme.surface
                border.width:activeFocus ? 1 : 0;border.color:Theme.accent
                activeFocusOnTab:true
                function activate():void {
                    if(modelData.name==="Lock") {
                        Quickshell.execDetached(["hyprlock","-c",Quickshell.env("HOME")+"/.config/hypr/hyprlock.conf"]);menu.services.closePopup();
                    } else menu.request(modelData.name);
                }
                Keys.onReturnPressed:activate()
                Keys.onSpacePressed:activate()
                Column {
                    anchors.centerIn:parent;spacing:6
                    Text {anchors.horizontalCenter:parent.horizontalCenter;text:tile.modelData.icon;color:tile.modelData.name==="Shutdown" ? Theme.warning : Theme.accent;font {family:Theme.iconFont;pixelSize:25} }
                    Text {anchors.horizontalCenter:parent.horizontalCenter;text:tile.modelData.name;color:Theme.text;font {family:Theme.font;pixelSize:12} }
                    Text {anchors.horizontalCenter:parent.horizontalCenter;text:tile.modelData.detail;color:Theme.muted;font {family:Theme.font;pixelSize:9} }
                }
                MouseArea {id:hit;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:tile.activate()}
            }
        }
    }
    Rectangle {
        visible:menu.pendingAction!=="";Layout.fillWidth:true;implicitHeight:120;radius:9;color:Theme.surface
        ColumnLayout {
            anchors {fill:parent;margins:16} spacing:10
            Text {text:menu.pendingAction+"?";color:Theme.warning;font {family:Theme.font;pixelSize:17} }
            Text {text:"Save your work before continuing.";color:Theme.muted;font {family:Theme.font;pixelSize:11} }
            RowLayout {
                FlatButton {id:cancelButton;text:"Keep working";onClicked:menu.cancel()}
                Item {Layout.fillWidth:true}
                FlatButton {text:menu.pendingAction;enabled:!command.running;onClicked:menu.confirm()}
            }
        }
    }
    Text {Layout.fillWidth:true;visible:menu.message!=="";text:menu.message;wrapMode:Text.Wrap;color:Theme.warning;font {family:Theme.font;pixelSize:11} }
}
