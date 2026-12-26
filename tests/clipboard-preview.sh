#!/bin/bash
# Run the popup with an isolated home and a stub backend, never the real clipboard.
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp ClipboardView.qml FlatButton.qml Theme.qml "$tmp/"
mkdir -m700 "$tmp/run"
mkdir -p "$tmp/.config/quickshell/minimal/scripts"
cat >"$tmp/.config/quickshell/minimal/scripts/clipboard.py" <<'PY'
import sys
from pathlib import Path
if sys.argv[1] == 'list':
    print('[{"label":"Synthetic Text","image":false,"token":"a"},{"label":"Image · png","image":true,"token":"b"}]')
elif sys.argv[1] == 'thumbnail':
    import base64
    import subprocess
    png = subprocess.check_output(['magick', '-size', '8x8', 'xc:blue', 'png:-'])
    print('data:image/png;base64,' + base64.b64encode(png).decode())
else:
    Path.home().joinpath('action').write_text(' '.join(sys.argv[1:]))
PY
cat >"$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
ShellRoot {
    id: root
    function closePopup() { console.log("CLIPBOARD_OK"); Qt.quit() }
    ClipboardView { id: view; services: root; width: 400; height: 420 }
    function thumbnailLoaded(item) {
        if (item instanceof Image && item.status === Image.Ready) return true
        for (const child of item.children)
            if (thumbnailLoaded(child)) return true
        return false
    }
    Timer {
        running: true; repeat: true; interval: 100
        onTriggered: {
            if (view.diagnostics.count !== 2 || !root.thumbnailLoaded(view)) return
            view.setSearch("text synth")
            if (view.diagnostics.matches !== 1) throw Error("Multi-word search")
            view.setSearch("missing")
            if (view.diagnostics.matches || view.activate("copy")) throw Error("Empty selection")
            view.setSearch("png")
            if (view.diagnostics.matches !== 1) throw Error("Image filter")
            view.confirmClear = true
            if (view.activate("copy")) throw Error("Confirmation must block copying")
            view.confirmClear = false
            view.activate("copy")
            stop()
        }
    }
}
QML
env -u WAYLAND_DISPLAY -u DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen QT_QPA_PLATFORMTHEME=generic QT_QUICK_BACKEND=software XDG_RUNTIME_DIR="$tmp/run" HOME="$tmp" timeout 6 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q CLIPBOARD_OK "$tmp/log"
test "$(cat "$tmp/action")" = "copy b"
