#!/bin/bash
# Run a private Quickshell and replace its palette while a widget is visible.
set -eu
cd "$(dirname "$0")/.."
qs=$(command -v qs || echo "$HOME/.local/bin/qs")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp *.qml *.js "$tmp/"
mkdir -m700 -p "$tmp/run" "$tmp/.local/state/minimal-shell"
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
ShellRoot {
    Window {
        visible: true; width: 240; height: 100
        FlatButton { id: button; text: Theme.accent }
    }
    Timer {
        interval: 100; running: true; repeat: true
        property int phase: 0
        onTriggered: {
            if (!phase && button.text === "#add7c7") {
                phase = 1
                console.log("SAGE_READY")
            } else if (phase === 1 && button.text === "#9cb8d3" && Theme.background === "#000000") {
                phase = 2
                console.log("WALLPAPER_READY")
            } else if (phase === 2 && button.text === "#add7c7") {
                console.log("RESTORED")
                Qt.quit()
            }
        }
    }
}
QML
env -u WAYLAND_DISPLAY -u DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen \
    QT_QPA_PLATFORMTHEME=generic QT_QUICK_BACKEND=software XDG_RUNTIME_DIR="$tmp/run" \
    HOME="$tmp" timeout 7 "$qs" --no-color -p "$tmp/shell.qml" > "$tmp/log" 2>&1 &
pid=$!
wait_for() {
    for _ in {1..55}; do
        if grep -q "$1" "$tmp/log"; then return; fi
        kill -0 "$pid" 2>/dev/null || break
        sleep .1
    done
    cat "$tmp/log"
    exit 1
}
wait_for SAGE_READY
python3 -c 'from scripts import palette; import sys; palette.install(palette.Path(sys.argv[1]), palette.dynamic("9cb8d3"))' "$tmp"
wait_for WALLPAPER_READY
python3 -c 'from scripts import palette; import sys; palette.install(palette.Path(sys.argv[1]), palette.SAGE)' "$tmp"
wait_for RESTORED
wait "$pid"
grep -E 'READY|RESTORED' "$tmp/log"
