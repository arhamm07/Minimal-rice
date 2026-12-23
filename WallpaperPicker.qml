pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ColumnLayout {
    id: picker
    required property var services
    property var images: []
    property string selectedPath: ""
    property string savedPath: ""
    property string message: ""
    readonly property bool busy: scan.running || services.applyingWallpaper
    readonly property var filtered: images.filter(image => image.name.toLowerCase().includes(search.text.toLowerCase()))
    readonly property var selected: images.find(image => image.path === selectedPath)
    readonly property var diagnostics: ({count: images.length, filteredCount: filtered.length,
        selected: selectedPath, saved: savedPath, busy: picker.busy, theme: paletteMode.currentText,
        previewStatus: preview.status, message: message})
    spacing: 8

    function selectIndex(index: int): bool {
        if (index < 0 || index >= filtered.length) return false;
        selectedPath = filtered[index].path;
        list.currentIndex = index;
        return true;
    }
    function setSearch(value: string): void { search.text = value; }
    function applySelection(): bool {
        if (!selectedPath || busy) return false;
        message = "Applying wallpaper...";
        services.setWallpaper(selectedPath, fit.currentText.toLowerCase(), paletteMode.currentText.toLowerCase());
        return true;
    }
    Process {
        id: scan
        command: ["python3", picker.services.wallpaperHelper, "list"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const data = JSON.parse(text);
                    if (data.error) { picker.message = data.error; return; }
                    picker.images = data.images;
                    picker.savedPath = data.selected;
                    picker.selectedPath = data.images.some(image => image.path === data.selected)
                        ? data.selected : (data.images.length ? data.images[0].path : "");
                    paletteMode.currentIndex = data.theme === "sage" ? 1 : 0
                    fit.currentIndex = Math.max(0, ["fill", "fit", "center", "stretch"].indexOf(data.mode));
                    picker.message = data.images.length ? "" : "Add PNG, JPEG, or WebP images to ~/Pictures/Wallpapers.";
                } catch (error) { picker.message = "Could not read wallpaper folder."; }
            }
        }
        onExited: (code, status) => { if (code !== 0) picker.message = "Could not scan ~/Pictures/Wallpapers."; }
    }
    Connections {
        target: picker.services
        function onWallpaperResult(result) {
            picker.message = result.error || result.message
            if (!result.error) picker.savedPath = result.path
        }
    }
    RowLayout {
        Layout.fillWidth: true
        TextField {
            id: search
            Layout.fillWidth: true
            placeholderText: "Search wallpapers"
            color: Theme.text
            placeholderTextColor: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
            selectByMouse: true
            background: Rectangle { color: Theme.surface; radius: 4; border.color: search.activeFocus ? Theme.accent : Theme.border }
            Keys.onDownPressed: { list.forceActiveFocus(); if (list.currentIndex < 0) list.currentIndex = 0; }
        }
        FlatButton { text: "Refresh"; enabled: !picker.busy; onClicked: scan.running = true }
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 164
        color: Theme.surface
        radius: 4
        clip: true
        Image {
            id: preview
            anchors.fill: parent
            asynchronous: true
            cache: false
            source: picker.selected ? picker.selected.url : ""
            sourceSize { width: 560; height: 200 }
            fillMode: Image.PreserveAspectFit
        }
        Text {
            anchors.centerIn: parent
            visible: preview.status !== Image.Ready
            text: preview.status === Image.Loading ? "Loading…" : "No preview"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 144
        model: picker.filtered
        clip: true
        reuseItems: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        currentIndex: -1
        Keys.onReturnPressed: picker.selectIndex(currentIndex)
        Keys.onSpacePressed: picker.selectIndex(currentIndex)
        onCurrentIndexChanged: { if (activeFocus && currentIndex >= 0) picker.selectIndex(currentIndex); }
        delegate: Rectangle {
            id: row
            required property var modelData
            required property int index
            width: list.width
            height: 28
            radius: 3
            color: picker.selectedPath === modelData.path ? Theme.selected : hit.containsMouse ? Theme.hover : "transparent"
            Text {
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 8 }
                text: (row.modelData.path === picker.savedPath ? "* " : "  ") + row.modelData.name
                color: picker.selectedPath === row.modelData.path ? Theme.accent : Theme.text
                elide: Text.ElideMiddle
                font { family: Theme.font; pixelSize: Theme.fontSize }
            }
            MouseArea {
                id: hit
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: picker.selectIndex(row.index)
                onDoubleClicked: { picker.selectIndex(row.index); picker.applySelection(); }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Text {
            Layout.fillWidth: true
            text: picker.filtered.length + " images"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.smallSize }
        }
        Rectangle { implicitWidth: 10; implicitHeight: 10; radius: 5; color: Theme.accent }
        Text {
            text: "Colors"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        FlatComboBox {
            id: paletteMode
            Accessible.name: "Colors"
            model: ["Wallpaper", "Sage"]
            implicitWidth: 110
            enabled: !picker.busy
        }
        FlatComboBox { id: fit; enabled: !picker.busy; model: ["Fill", "Fit", "Center", "Stretch"]; implicitWidth: 90 }
        FlatButton { text: picker.services.applyingWallpaper ? "Applying…" : "Apply"; enabled: !!picker.selectedPath && !picker.busy; onClicked: picker.applySelection() }
    }
    Text {
        Layout.fillWidth: true
        visible: picker.message !== ""
        textFormat: Text.PlainText
        text: picker.message
        wrapMode: Text.Wrap
        color: Theme.accent
        font { family: Theme.font; pixelSize: Theme.smallSize }
    }
}
