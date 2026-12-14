pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: combo
    font { family: "Noto Sans Mono"; pixelSize: 12 }
    padding: 8
    rightPadding: 26
    background: Rectangle {
        color: "#252b32"
        border.color: combo.activeFocus ? "#a9b9c9" : "#35404b"
        border.width: 1
    }
    contentItem: Text {
        text: combo.displayText
        color: "#d4dbe2"
        font: combo.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        x: combo.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        text: "v"
        color: "#a9b9c9"
        font: combo.font
    }
    delegate: ItemDelegate {
        required property int index
        width: combo.width
        text: combo.textAt(index)
        font: combo.font
        highlighted: combo.highlightedIndex === index
        background: Rectangle { color: parent.highlighted ? "#35404b" : "#252b32" }
        contentItem: Text { text: parent.text; color: "#d4dbe2"; font: combo.font; elide: Text.ElideRight }
    }
    popup: Popup {
        y: combo.height
        width: combo.width
        padding: 1
        implicitHeight: Math.min(contentItem.implicitHeight + 2, 180)
        background: Rectangle { color: "#252b32"; border.color: "#485664" }
        contentItem: ListView {
            implicitHeight: contentHeight
            clip: true
            model: combo.popup.visible ? combo.delegateModel : null
            currentIndex: combo.highlightedIndex
        }
    }
}
