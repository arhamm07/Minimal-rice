pragma ComponentBehavior: Bound
import QtQuick
import QtQml.Models
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Services.Notifications

Scope {
    id: notices
    readonly property var items: server.trackedNotifications.values
    property var targetScreen: Quickshell.screens[0] || null
    property bool doNotDisturb: false
    readonly property bool fullscreenQuiet: Quickshell.screens.some(s => Hyprland.monitorFor(s)?.activeWorkspace?.hasFullscreen === true)
    // Quickshell can drop the other monitor's active workspace on a focus change.
    // Coalesce compositor events, with no polling while the desktop is idle.
    Timer {
        id: syncDisplays
        interval: 60
        running: true
        onTriggered: Hyprland.refreshMonitors()
    }
    Connections {
        target: Hyprland
        function onRawEvent(event) {
            if (["focusedmon", "workspacev2", "moveworkspacev2", "monitoraddedv2", "monitorremoved"].includes(event.name))
                syncDisplays.restart()
        }
    }
    readonly property bool quiet: doNotDisturb || fullscreenQuiet
    readonly property var popupItems: quiet
        ? items.filter(n => n.urgency === NotificationUrgency.Critical) : items
    property var history: []
    property bool historyOpen: false
    property var historyScreen: null
    function remember(notification): void {
        const kept = history.filter(n => n.id !== notification.id);
        if (!notification.transient) kept.unshift({id: notification.id,
            app: String(notification.appName || "Notification").slice(0, 120),
            summary: String(notification.summary).slice(0, 400),
            body: String(notification.body).slice(0, 2000), time: new Date()});
        history = kept.slice(0, 100);
    }
    function clearHistory(): void { history = []; }
    function toggleHistory(): void {
        historyScreen = Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused)
            || Quickshell.screens[0] || null;
        historyOpen = !historyOpen;
    }
    function toggleDnd(): bool {
        doNotDisturb = !doNotDisturb;
        return doNotDisturb;
    }
    NotificationServer {
        id: server
        keepOnReload: false
        persistenceSupported: false
        bodySupported: true
        bodyMarkupSupported: false
        bodyHyperlinksSupported: false
        bodyImagesSupported: false
        actionsSupported: true
        actionIconsSupported: false
        imageSupported: false
        inlineReplySupported: false
        onNotification: notification => {
            notices.remember(notification);
            notices.targetScreen = Quickshell.screens.find(s => Hyprland.monitorFor(s)?.focused)
                || Quickshell.screens[0] || null;
            if (notices.quiet && notification.urgency !== NotificationUrgency.Critical) {
                notification.expire();
                return;
            }
            notification.tracked = true;
            // Bounded, in-memory only. No message bodies or history written to disk.
            const current = server.trackedNotifications.values;
            if (current.length >= 32) current[0].expire();
        }
    }
    Connections {
        target: Quickshell
        function onScreensChanged(): void {
            if (!Quickshell.screens.includes(notices.historyScreen)) notices.historyOpen = false;
            if (!Quickshell.screens.includes(notices.targetScreen))
                notices.targetScreen = Quickshell.screens[0] || null;
        }
    }
    function dismissAll(): void {
        const copy = Array.from(items);
        for (const notice of copy) notice.dismiss();
    }
    IpcHandler {
        target: "notifications"
        function status(): string {
            return JSON.stringify({count: notices.items.length, visible: stack.active,
                dnd: notices.doNotDisturb, fullscreenQuiet: notices.fullscreenQuiet, ids: notices.items.map(n => n.id),
                historyCount: notices.history.length, historyVisible: historyPanel.active});
        }
        function toggleHistory(): void { notices.toggleHistory(); }
        function closeHistory(): void { notices.historyOpen = false; }
        function clearHistory(): void { notices.clearHistory(); }
        function removeHistory(id: int): void { notices.history = notices.history.filter(n => n.id !== id); }
        function toggleDnd(): bool { return notices.toggleDnd(); }
        function dismissAll(): void { notices.dismissAll(); }
        function dismiss(id: int): bool {
            const n = notices.items.find(n => n.id === id);
            if (!n) return false;
            n.dismiss(); return true;
        }
    }
    // Timers exist only while notifications do, including off-screen cards.
    Instantiator {
        model: server.trackedNotifications
        delegate: QtObject {
            id: expiry
            required property var modelData
            function reset(): void {
                timer.stop();
                notices.remember(modelData);
                if (modelData.expireTimeout !== 0 && modelData.urgency !== NotificationUrgency.Critical)
                    timer.start();
            }
            property Timer timer: Timer {
                interval: expiry.modelData.expireTimeout > 0 ? expiry.modelData.expireTimeout : 6000
                running: expiry.modelData.expireTimeout !== 0 && expiry.modelData.urgency !== NotificationUrgency.Critical
                onTriggered: expiry.modelData.expire()
            }
            property Connections updates: Connections {
                target: expiry.modelData
                function onSummaryChanged(): void { expiry.reset(); }
                function onBodyChanged(): void { expiry.reset(); }
                function onExpireTimeoutChanged(): void { expiry.reset(); }
                function onUrgencyChanged(): void { expiry.reset(); }
                function onTransientChanged(): void { notices.remember(expiry.modelData); }
                function onAppNameChanged(): void { notices.remember(expiry.modelData); }
            }
        }
    }
    LazyLoader {
        id: historyPanel
        active: notices.historyOpen && notices.historyScreen !== null
        NotificationHistory { service: notices; screen: notices.historyScreen }
    }
    LazyLoader {
        id: stack
        active: notices.popupItems.length > 0 && notices.targetScreen !== null
        PanelWindow {
            id: window
            screen: notices.targetScreen
            anchors { top: true; right: true }
            margins { top: Theme.barSpace; right: Theme.barGap }
            implicitWidth: Math.min(380, screen ? screen.width - 16 : 380)
            implicitHeight: Math.min(cards.implicitHeight, screen ? Math.max(100, screen.height - 80) : 540)
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "minimal-notifications"
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            color: "transparent"
            Flickable {
                anchors.fill: parent
                clip: true
                contentHeight: cards.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: cards
                    width: parent.width
                    spacing: 8
                    Repeater {
                        model: notices.popupItems
                        delegate: Rectangle {
                            id: card
                            required property var modelData
                            width: cards.width
                            height: content.implicitHeight + 24
                            color: Theme.background
                            radius: 9
                            border.width: 1
                            border.color: modelData.urgency === NotificationUrgency.Critical ? Theme.warning : Theme.border
                            Column {
                                id: content
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                                spacing: 8
                                Row {
                                    width: parent.width
                                    Item {
                                        width: 15; height: close.height
                                        Rectangle {
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: 7; height: 7; radius: 4
                                            color: card.modelData.urgency === NotificationUrgency.Critical ? Theme.warning : Theme.accent
                                        }
                                    }
                                    Text {
                                        width: parent.width - close.width - 15
                                        text: card.modelData.appName || "Notification"
                                        textFormat: Text.PlainText
                                        elide: Text.ElideRight
                                        color: Theme.accent
                                        font { family: Theme.font; pixelSize: Theme.fontSize; weight: Font.DemiBold }
                                    }
                                    FlatButton { id: close; text: "×"; Accessible.name: "Dismiss"; implicitWidth: 24; padding: 2; onClicked: card.modelData.dismiss() }
                                }
                                Text {
                                    width: parent.width
                                    text: card.modelData.summary
                                    textFormat: Text.PlainText
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 3
                                    elide: Text.ElideRight
                                    color: Theme.text
                                    font { family: Theme.font; pixelSize: Theme.labelSize; weight: Font.DemiBold }
                                }
                                Text {
                                    width: parent.width
                                    visible: text !== ""
                                    text: card.modelData.body
                                    textFormat: Text.PlainText
                                    wrapMode: Text.Wrap
                                    maximumLineCount: 5
                                    elide: Text.ElideRight
                                    color: Theme.muted
                                    font { family: Theme.font; pixelSize: Theme.fontSize }
                                }
                                Flow {
                                    width: parent.width
                                    spacing: 6
                                    visible: card.modelData.actions.length > 0
                                    Repeater {
                                        model: card.modelData.actions
                                        delegate: FlatButton {
                                            required property var modelData
                                            text: modelData.text
                                            width: Math.min(implicitWidth, content.width)
                                            onClicked: modelData.invoke()
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
