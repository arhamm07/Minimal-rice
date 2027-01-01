import QtQuick
import Quickshell.Services.Notifications

// The timer remains authoritative when the cue is hidden or animations are disabled.
Timer {
    id: expiry
    required property var notification
    property bool shown: true
    property double deadline: 0
    property real remaining: 0
    signal updated()
    property NumberAnimation cue: NumberAnimation {
        target: expiry
        property: "remaining"
        to: 0
    }
    function showCue(milliseconds: int): void {
        cue.stop()
        remaining = shown && running ? milliseconds / interval : 0
        if (remaining > 0) {
            cue.duration = milliseconds
            cue.start()
        }
    }
    onShownChanged: showCue(Math.max(0, Math.min(interval, deadline - Date.now())))
    onTriggered: {
        showCue(0)
        notification.expire()
    }
    function reset(): void {
        stop()
        if (notification.expireTimeout !== 0 && notification.urgency !== NotificationUrgency.Critical) {
            interval = notification.expireTimeout > 0 ? notification.expireTimeout : 6000
            deadline = Date.now() + interval
            start()
        }
        showCue(interval)
    }
    Component.onCompleted: reset()
    property Connections changes: Connections {
        target: expiry.notification
        function onSummaryChanged(): void { expiry.reset(); expiry.updated() }
        function onBodyChanged(): void { expiry.reset(); expiry.updated() }
        function onExpireTimeoutChanged(): void { expiry.reset() }
        function onUrgencyChanged(): void { expiry.reset() }
        function onTransientChanged(): void { expiry.reset(); expiry.updated() }
        function onAppNameChanged(): void { expiry.reset(); expiry.updated() }
        function onActionsChanged(): void { expiry.reset() }
        function onHintsChanged(): void { expiry.reset() }
    }
}
