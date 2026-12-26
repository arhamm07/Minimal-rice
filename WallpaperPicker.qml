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
    property string savedMode: "fill"
    function previousImage(): var {
        const saved = images.find(image => image.path === savedPath)
        return saved ? {url: saved.url, mode: savedMode} : null
    }
    property string message: ""
    readonly property bool busy: scan.running || services.applyingWallpaper
    readonly property var filtered: images.filter(image => image.name.toLowerCase().includes(search.text.toLowerCase()))
    readonly property var selected: images.find(image => image.path === selectedPath)
    readonly property var diagnostics: ({count: images.length, filteredCount: filtered.length,
        selected: selectedPath, saved: savedPath, busy: picker.busy, theme: paletteMode.currentText,
        accent: previewAccent, canUndo: canUndo, previewStatus: preview.status, message: message})
    spacing: 8

    property bool canUndo: false
    property string previewAccent: ""
    property var swatches: []
    readonly property bool canApply: !!selectedPath && filtered.some(image => image.path === selectedPath) && !busy
    property bool fallback: false
    property int revision: 0
    property string scanError: ""
    property bool rescan: false
    function queuePreview(): void {
        revision++
        previewAccent = ""
        swatches = []
        fallback = false
        delay.stop()
        if (paletteMode.currentText === "Sage") {
            previewAccent = "#add7c7"
            swatches = ["#151b21", "#263e3c", previewAccent]
        }
        else if (selectedPath) delay.restart()
    }
    onSelectedPathChanged: queuePreview()
    Timer {
        id: delay
        interval: 180
        onTriggered: {
            if (sample.running) { restart(); return }
            sample.revision = picker.revision
            sample.command = ["python3", picker.services.wallpaperHelper, "preview", picker.selectedPath]
            sample.running = true
        }
    }
    Process {
        id: sample
        property int revision: -1
        stdout: StdioCollector {
            onStreamFinished: {
                if (sample.revision !== picker.revision || sample.command[3] !== picker.selectedPath || paletteMode.currentText === "Sage") return
                try {
                    const data = JSON.parse(text)
                    if (data.error) { picker.message = data.error; return }
                    picker.previewAccent = "#" + data.accent
                    picker.fallback = data.fallback
                    if (data.colors) picker.swatches = [data.colors.background, data.colors.selected, data.accent].map(c => "#" + c)
                } catch (_) { picker.message = "Could not preview colors." }
            }
        }
    }
    function selectIndex(index: int): bool {
        if (index < 0 || index >= filtered.length) return false;
        selectedPath = filtered[index].path;
        list.currentIndex = index;
        return true;
    }
    function moveSelection(step: int): void {
        if (busy || !filtered.length) return
        const current = filtered.findIndex(image => image.path === selectedPath)
        const next = current < 0 ? (step > 0 ? 0 : filtered.length - 1)
            : Math.max(0, Math.min(filtered.length - 1, current + step))
        selectIndex(next)
        list.positionViewAtIndex(next, ListView.Contain)
    }
    function refresh(error: string): void {
        scanError = error
        if (scan.running) rescan = true
        else scan.running = true
    }
    function setSearch(value: string): void { search.text = value; }
    function applySelection(): bool {
        if (!canApply) return false;
        message = "Applying wallpaper...";
        services.setWallpaper(selectedPath, fit.currentText.toLowerCase(), paletteMode.currentText.toLowerCase(), previousImage());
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
                    picker.canUndo = data.canUndo
                    picker.savedPath = data.selected;
                    picker.savedMode = data.mode || "fill"
                    picker.selectedPath = data.images.some(image => image.path === data.selected)
                        ? data.selected : (data.images.length ? data.images[0].path : "");
                    paletteMode.currentIndex = data.theme === "sage" ? 1 : 0
                    fit.currentIndex = Math.max(0, ["fill", "fit", "center", "stretch"].indexOf(data.mode));
                    picker.queuePreview()
                    Qt.callLater(() => {
                        const index = picker.filtered.findIndex(image => image.path === picker.selectedPath)
                        if (index >= 0) list.positionViewAtIndex(index, ListView.Contain)
                    })
                    picker.message = picker.scanError || (data.images.length ? "" : "Add PNG, JPEG, or WebP images to ~/Pictures/Wallpapers.")
                } catch (error) { picker.message = "Could not read wallpaper folder."; }
            }
        }
        onExited: (code, status) => {
            if (picker.rescan) {
                picker.rescan = false
                Qt.callLater(() => scan.running = true)
            } else if (code !== 0) picker.message = "Could not scan ~/Pictures/Wallpapers."
        }
    }
    Connections {
        target: picker.services
        function onWallpaperResult(result) {
            picker.message = result.error || result.message
            if (result.error || scan.running) {
                picker.refresh(result.error || result.message)
            } else {
                picker.canUndo = result.canUndo
                picker.savedPath = result.path
                picker.savedMode = result.mode || "fill"
                picker.selectedPath = result.path
                paletteMode.currentIndex = result.theme === "sage" ? 1 : 0
                fit.currentIndex = ["fill", "fit", "center", "stretch"].indexOf(result.mode)
                search.clear()
                list.currentIndex = picker.images.findIndex(image => image.path === result.path)
                list.positionViewAtIndex(list.currentIndex, ListView.Contain)
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        TextField {
            id: search
            focus: true
            Layout.fillWidth: true
            placeholderText: "Search wallpapers"
            color: Theme.text
            placeholderTextColor: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
            selectByMouse: true
            background: Rectangle { color: Theme.surface; radius: 4; border.color: search.activeFocus ? Theme.accent : Theme.border }
            Keys.onDownPressed: picker.moveSelection(1)
            Keys.onUpPressed: picker.moveSelection(-1)
        }
        FlatButton { text: "Refresh"; enabled: !picker.busy; onClicked: { search.forceActiveFocus(); picker.refresh("") } }
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 228
        color: Theme.surface
        radius: 4
        clip: true
        Image {
            id: preview
            anchors.fill: parent
            asynchronous: true
            cache: false
            source: picker.selected ? picker.selected.url : ""
            sourceSize { width: 560; height: 260 }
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
        keyNavigationEnabled: false
        Keys.onDownPressed: picker.moveSelection(1)
        Keys.onUpPressed: picker.moveSelection(-1)
        Keys.onReturnPressed: picker.selectIndex(currentIndex)
        Keys.onSpacePressed: picker.selectIndex(currentIndex)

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
                onClicked: { list.forceActiveFocus(); picker.selectIndex(row.index) }
                onDoubleClicked: { picker.selectIndex(row.index); picker.applySelection(); }
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        Text {
            Layout.fillWidth: true
            text: picker.filtered.length + " images   ↑ ↓  Preview"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.smallSize }
        }
        Repeater {
            model: picker.swatches
            Rectangle {
                required property string modelData
                implicitWidth: 22; implicitHeight: 14; radius: 4
                color: modelData
                border.color: Theme.border
            }
        }
        Text {
            text: picker.fallback ? "Sage" : picker.previewAccent || "…"
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        FlatComboBox {
            id: paletteMode
            onCurrentTextChanged: picker.queuePreview()
            Accessible.name: "Colors"
            model: ["Wallpaper", "Sage"]
            implicitWidth: 110
            enabled: !picker.busy
        }
        FlatComboBox { id: fit; enabled: !picker.busy; model: ["Fill", "Fit", "Center", "Stretch"]; implicitWidth: 90 }
        Item { Layout.fillWidth: true }
        FlatButton {
            text: "Undo"
            visible: picker.canUndo
            enabled: !picker.busy
            onClicked: picker.services.undoWallpaper(picker.previousImage())
        }
        FlatButton { text: picker.services.applyingWallpaper ? "Applying…" : "Apply"; enabled: picker.canApply; onClicked: picker.applySelection() }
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
