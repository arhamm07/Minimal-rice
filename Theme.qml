pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: theme
    property var colors: ({})
    FileView {
        path: Quickshell.env("HOME") + "/.local/state/minimal-shell/palette.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoadFailed: theme.colors = ({})
        onLoaded: {
            try {
                const data = JSON.parse(text())
                const keys = ["background", "surface", "hover", "selected", "border", "text", "muted", "accent"]
                theme.colors = keys.every(k => /^[0-9a-f]{6}$/.test(data[k])) ? data : ({})
            } catch (_) { theme.colors = ({}) }
        }
    }
    readonly property string background: "#" + (colors.background ?? "151b21")
    readonly property string surface: "#" + (colors.surface ?? "1e2730")
    readonly property string hover: "#" + (colors.hover ?? "2a3741")
    readonly property string selected: "#" + (colors.selected ?? "263e3c")
    readonly property string border: "#" + (colors.border ?? "34434d")
    readonly property string text: "#" + (colors.text ?? "d3dce2")
    readonly property string muted: "#" + (colors.muted ?? "8d9da8")
    readonly property string accent: "#" + (colors.accent ?? "add7c7")
    readonly property string warning: "#e2b48d"
    readonly property string font: "JetBrainsMono Nerd Font"
    readonly property int fontSize: 12
    readonly property string iconFont: font
    readonly property int smallSize: 11
    readonly property int labelSize: 13
    readonly property int headingSize: 14
    readonly property int iconSize: 14
    // Set false for the original continuous bar.
    readonly property bool splitBar: true
    readonly property int barHeight: splitBar ? 30 : 32
    readonly property int barGap: splitBar ? 6 : 8
    readonly property int barSpace: barHeight + 2 * barGap
}
