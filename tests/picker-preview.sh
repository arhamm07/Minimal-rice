#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp WallpaperPicker.qml FlatButton.qml FlatComboBox.qml Theme.qml "$tmp/"
mkdir -m700 "$tmp/run"
cat >"$tmp/helper.py" <<'PY'
from pathlib import Path
import sys, json
marker = Path(__file__).with_name('calls')
if sys.argv[1] == 'list':
    calls = int(marker.read_text()) + 1 if marker.exists() else 1
    marker.write_text(str(calls))
    print(json.dumps(dict(images=[dict(name=x, path=x, url='') for x in 'abc'], selected='a',
                          theme='wallpaper', mode='fill', canUndo=calls < 3)))
else:
    print(json.dumps(dict(accent='abcdef' if marker.read_text() == '1' else 'c5c5c5', fallback=False)))
PY
cat > "$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell
ShellRoot {
    id: root
    property string wallpaperHelper: Quickshell.env("HOME") + "/helper.py"
    property bool applyingWallpaper: false
    signal wallpaperResult(var result)
    WallpaperPicker { id: picker; services: root; width: 532; height: 490 }
    Timer {
        interval: 100; running: true; repeat: true
        property int step: 0
        onTriggered: {
            if (picker.busy) return
            if (step === 0 && picker.previewAccent === "#abcdef") {
                picker.moveSelection(1)
                if (picker.selectedPath !== "b") throw Error("Down must select the next image")
                picker.moveSelection(-1)
                picker.moveSelection(-1)
                if (picker.selectedPath !== "a") throw Error("Up must stop at the beginning")
                picker.setSearch("c")
                picker.moveSelection(1)
                if (picker.selectedPath !== "c") throw Error("Filtered navigation")
                picker.setSearch("missing")
                picker.moveSelection(-1)
                if (picker.selectedPath !== "c" || picker.applySelection()) throw Error("No matching images")
                picker.setSearch("")
                step++
                picker.refresh("")
            } else if (step === 1 && picker.previewAccent === "#c5c5c5") {
                step++
                root.wallpaperResult({error: "Failed"})
            } else if (step === 2 && !picker.canUndo && picker.message === "Failed") {
                console.log("PICKER_OK")
                Qt.quit()
            }
        }
    }
}
QML
env -u WAYLAND_DISPLAY -u DISPLAY -u HYPRLAND_INSTANCE_SIGNATURE QT_QPA_PLATFORM=offscreen QT_QPA_PLATFORMTHEME=generic QT_QUICK_BACKEND=software XDG_RUNTIME_DIR="$tmp/run" HOME="$tmp" timeout 6 "$qs" --no-color -p "$tmp/shell.qml" 2>&1 | tee "$tmp/log"
grep -q PICKER_OK "$tmp/log"
