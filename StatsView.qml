pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Io
import "Theme.js" as Theme

ColumnLayout {
    id: view
    required property var services
    property var apps: []
    property string message: "Reading applications…"
    readonly property string sortKey: services.usageSort
    readonly property var sorted: apps.slice().sort((a,b) =>
        b[sortKey] - a[sortKey] || b.ram - a.ram || a.name.localeCompare(b.name))
    readonly property var diagnostics: ({count: apps.length, sort: sortKey})
    spacing: 6

    function memory(bytes: real): string {
        const mib = bytes / 1048576;
        return mib >= 1024 ? (mib / 1024).toFixed(2) + " GiB" : mib.toFixed(1) + " MiB";
    }

    Process {
        id: sampler
        command: ["python3", Quickshell.env("HOME") + "/.config/quickshell/minimal/scripts/app_usage.py"]
        running: true
        stdout: SplitParser {
            onRead: data => {
                try {
                    view.apps = JSON.parse(data);
                    view.message = view.apps.length ? "" : "No applications found";
                } catch (error) { view.message = "Could not read application usage"; }
            }
        }
        onExited: {
            view.apps = [];
            view.message = "Sampler stopped. Reopen to retry.";
        }
    }
    Component.onDestruction: sampler.running = false

    component Label: Text {
        textFormat: Text.PlainText
        font { family: Theme.font; pixelSize: Theme.fontSize }
        color: Theme.text
        elide: Text.ElideRight
    }
    component SortButton: FlatButton {
        id: sortButton
        required property string key
        required property string title
        Layout.preferredWidth: 84
        padding: 4
        text: title + (view.sortKey === key ? " ↓" : "")
        Accessible.name: "Sort by " + title
        contentItem: Label {
            text: sortButton.text
            horizontalAlignment: Text.AlignRight
            color: view.sortKey === sortButton.key ? Theme.accent : Theme.muted
        }
        onClicked: view.services.usageSort = key
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.leftMargin: 8
        Layout.rightMargin: 8
        spacing: 8
        Label { Layout.fillWidth: true; text: "Application"; color: Theme.muted }
        SortButton { key: "cpu"; title: "CPU" }
        SortButton { key: "ram"; title: "RAM" }
    }
    ListView {
        id: list
        Layout.fillWidth: true
        implicitHeight: 320
        clip: true
        reuseItems: true
        model: view.sorted.length
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property int index
            readonly property var app: view.sorted[index]
            width: list.width
            height: 32
            radius: 4
            color: index % 2 === 0 ? Theme.surface : "transparent"
            RowLayout {
                anchors { fill: parent; leftMargin: 8; rightMargin: 12 }
                spacing: 8
                Label { Layout.fillWidth: true; Layout.preferredWidth: 0; text: row.app?.name ?? "" }
                Label {
                    visible: row.app?.count > 1
                    text: "×" + (row.app?.count ?? 0)
                    color: Theme.muted
                    font.pixelSize: Theme.smallSize
                }
                Label {
                    Layout.preferredWidth: 84
                    horizontalAlignment: Text.AlignRight
                    color: view.sortKey === "cpu" ? Theme.accent : Theme.text
                    text: row.app?.cpu >= 0 ? row.app.cpu.toFixed(1) + "%" : "—"
                }
                Label {
                    Layout.preferredWidth: 84
                    horizontalAlignment: Text.AlignRight
                    color: view.sortKey === "ram" ? Theme.accent : Theme.text
                    text: view.memory(row.app?.ram ?? 0)
                }
            }
        }
        Label { anchors.centerIn: parent; visible: list.count === 0; text: view.message; color: Theme.muted }
    }
    Connections {
        target: view.services
        function onUsageSortChanged(): void { list.positionViewAtBeginning(); }
    }
    Label {
        text: "CPU · whole system     RAM · resident memory"
        color: Theme.muted
        font.pixelSize: Theme.smallSize
    }
}
