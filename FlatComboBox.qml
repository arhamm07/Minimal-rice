pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: combo
    font { family: Theme.font; pixelSize: Theme.fontSize }
    hoverEnabled: true
    padding: 8
    rightPadding: 26
    background: Rectangle {
        radius: 6
        color: combo.hovered ? Theme.hover : Theme.surface
        border.color: combo.visualFocus ? Theme.accent : Theme.border
        border.width: 1
    }
    contentItem: Text {
        text: combo.displayText
        textFormat: Text.PlainText
        color: Theme.text
        font: combo.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        x: combo.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        text: "▾"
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
        background: Rectangle { color: option.highlighted ? Theme.selected : Theme.surface }
        contentItem: Text { text: option.text; textFormat: Text.PlainText; color: option.highlighted ? Theme.accent : Theme.text; font: combo.font; elide: Text.ElideRight }
    }
    popup: Popup {
        y: combo.height
        width: combo.width
        padding: 1
        implicitHeight: Math.min(contentItem.implicitHeight + 2, 180)
        background: Rectangle { color: Theme.surface; border.color: Theme.border; radius: 6 }
        contentItem: ListView {
            implicitHeight: contentHeight
            clip: true
            model: combo.popup.visible ? combo.delegateModel : null
            currentIndex: combo.highlightedIndex
        }
    }
}
