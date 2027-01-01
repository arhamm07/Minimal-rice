#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp FlatSlider.qml NotificationExpiry.qml Theme.qml TickTrack.qml "$tmp/"
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
import Quickshell.Services.Notifications
ShellRoot {
    QtObject {
        id: notice
        property string summary: "Start"
        property string body: ""
        property string appName: "Example"
        signal transientChanged()
        property var actions: []
        property var hints: ({})
        property int expireTimeout: 500
        property int urgency: NotificationUrgency.Normal
        property int expirations: 0
        function expire() { expirations++ }
    }
    NotificationExpiry { id: expiry; notification: notice }
    Timer {
        running: true
        interval: 150
        onTriggered: {
            if (!(expiry.remaining > 0 && expiry.remaining < 1)) throw Error("Timed progress")
            expiry.shown = false
            if (expiry.remaining !== 0 || !expiry.running) throw Error("Hidden timer")
            expiry.shown = true
            if (!(expiry.remaining > 0 && expiry.remaining < 1)) throw Error("Resumed cue")
            notice.summary = "Replacement"
            if (expiry.remaining !== 1) throw Error("Replacement did not restart")
            notice.expireTimeout = 0
            if (expiry.running || expiry.remaining !== 0) throw Error("Persistent cue")
            notice.urgency = NotificationUrgency.Critical
            notice.expireTimeout = 80
            if (expiry.running || expiry.remaining !== 0) throw Error("Critical cue")
            notice.urgency = NotificationUrgency.Normal
            if (!expiry.running || expiry.remaining !== 1) throw Error("Timed replacement")
            expiry.shown = false
            checkExpiry.start()
        }
    }
    Timer {
        id: checkExpiry
        interval: 300
        onTriggered: {
            if (notice.expirations !== 1 || expiry.remaining !== 0) throw Error("Expiry")
            console.log("EXPIRY_OK")
            Qt.quit()
        }
    }
    FlatSlider {
        id: slider
        width: 340
        from: 5; to: 100
        Component.onCompleted: {
            value = from
            if (filledTicks !== 0) throw Error("Minimum")
            value = to
            if (filledTicks !== tickCount || tickCount < 2) throw Error("Maximum")
            value = (from + to) / 2
            if (filledTicks !== Math.round(tickCount / 2)) throw Error("Midpoint")
            console.log("EMBER_OK")
        }
    }
}
QML
env QT_QPA_PLATFORMTHEME=basic QT_QPA_PLATFORM=offscreen XDG_RUNTIME_DIR="$tmp" HOME="$tmp" timeout 4 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q EXPIRY_OK "$tmp/log"
grep -q EMBER_OK "$tmp/log"
grep -Fq 'text = ●  $TIME12' config/hypr/hyprlock.conf
