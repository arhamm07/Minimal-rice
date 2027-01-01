#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp FlatSlider.qml Theme.qml "$tmp/"
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
ShellRoot {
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
            Qt.callLater(Qt.quit)
        }
    }
}
QML
env QT_QPA_PLATFORMTHEME=basic QT_QPA_PLATFORM=offscreen XDG_RUNTIME_DIR="$tmp" HOME="$tmp" timeout 4 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q EMBER_OK "$tmp/log"
grep -Fq 'text = ●  $TIME12' config/hypr/hyprlock.conf
