pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import "Theme.js" as Theme

ComboBox {
    id: combo
    font { family: Theme.font; pixelSize: Theme.fontSize }
    padding: 8
    rightPadding: 26
    background: Rectangle {
        radius: 4
        color: Theme.surface
        border.color: combo.activeFocus ? Theme.accent : Theme.border
        border.width: 1
    }
    contentItem: Text {
        text: combo.displayText
        color: Theme.text
        font: combo.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        x: combo.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        text: "v"
        color: Theme.accent
        font: combo.font
    }
    delegate: ItemDelegate {
        id: option
        required property int index
        width: combo.width
        text: combo.textAt(index)
        font: combo.font
        highlighted: combo.highlightedIndex === index
        background: Rectangle { color: option.highlighted ? Theme.hover : Theme.surface }
        contentItem: Text { text: option.text; color: Theme.text; font: combo.font; elide: Text.ElideRight }
    }
    popup: Popup {
        y: combo.height
        width: combo.width
        padding: 1
        implicitHeight: Math.min(contentItem.implicitHeight + 2, 180)
        background: Rectangle { color: Theme.surface; border.color: Theme.border; radius: 4 }
        contentItem: ListView {
            implicitHeight: contentHeight
            clip: true
            model: combo.popup.visible ? combo.delegateModel : null
            currentIndex: combo.highlightedIndex
        }
    }
}
