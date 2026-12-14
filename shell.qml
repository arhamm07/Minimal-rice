import QtQuick
import Quickshell

ShellRoot {
    Variants {
        model: Quickshell.screens

        PanelWindow {
            required property var modelData
            screen: modelData
            anchors {
                top: true
                left: true
                right: true
            }
            implicitHeight: 28
            exclusiveZone: 28
            color: "#17191c"

            Text {
                anchors.left: parent.left
                anchors.leftMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                text: "minimal"
                color: "#c7ccd1"
                font.family: "Noto Sans Mono"
                font.pixelSize: 12
                renderType: Text.NativeRendering
            }
        }
    }
}
