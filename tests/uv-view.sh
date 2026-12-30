#!/bin/bash
# Exercise the real component with two fake environments and an isolated clipboard.
set -eu
cd "$(dirname "$0")/.."
qs=$(command -v qs)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/.config/quickshell/minimal/scripts" "$tmp/bin"
cp scripts/uv_reference.py "$tmp/.config/quickshell/minimal/scripts/"
cp UvView.qml Theme.qml Flat{ComboBox,Button}.qml "$tmp/"
for name in alpha 'two words<b>'; do
    envdir="$tmp/.venvs/$name"
    mkdir -p "$envdir/bin"
    touch "$envdir/pyvenv.cfg" "$envdir/bin/activate"
    ln -s /usr/bin/python3 "$envdir/bin/python"
done
cat >"$tmp/bin/wl-copy" <<'SH'
#!/bin/sh
test ! -f "$HOME/copied" || exit 1
printf '%s' "$4" > "$HOME/copied"
SH
chmod +x "$tmp/bin/wl-copy"
cat >"$tmp/shell.qml" <<'QML'
import QtQuick
import Quickshell

ShellRoot {
    UvView {
        id: view
        visible: false
        width: 528
        property int stage: 0
        Timer {
            running: true
            repeat: true
            interval: 150
            onTriggered: {
                if (view.catalog.names.length !== 2) return
                const fields = view.children[0].children
                if (view.stage === 0) {
                    if (view.matches[0].command !== "source ~/.venvs/alpha/bin/activate") throw Error("Initial environment")
                    if (fields[1].contentItem.textFormat !== Text.PlainText) throw Error("Environment markup")
                    view.group = 1
                    if (view.matches.length < 10) throw Error("Missing packages")
                    fields[1].currentIndex = 1
                    fields[0].text = "conda activate"
                    if (view.matches.length !== 1) throw Error("Search failed")
                    fields[0].accepted()
                    view.stage++
                } else if (view.stage === 1 && view.message === "Copied to clipboard") {
                    view.copyAt(0)
                    view.stage++
                } else if (view.stage === 2 && view.message.startsWith("Copy failed")) {
                    fields[0].text = "nonexistent"
                    if (view.matches.length) throw Error("Search did not clear")
                    fields[0].accepted()
                    console.log("UV_VIEW_OK")
                    Qt.quit()
                }
            }
        }
    }
}
QML
HOME="$tmp" PATH="$tmp/bin:$PATH" timeout 6 "$qs" --no-color -p "$tmp/shell.qml" >"$tmp/log" 2>&1 || { cat "$tmp/log"; exit 1; }
cat "$tmp/log"
grep -q UV_VIEW_OK "$tmp/log"
test "$(cat "$tmp/copied")" = "source ~/.venvs/'two words<b>'/bin/activate"
