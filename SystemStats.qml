pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

Scope {
    id: stats
    property real cpuPercent: -1
    property real memoryUsedGiB: -1
    property real memoryTotalGiB: -1
    property real memoryPercent: -1
    property real previousTotal: -1
    property real previousIdle: -1
    property int samples: 0
    readonly property string cpuText: cpuPercent < 0 ? "CPU --" : "CPU " + String(Math.round(cpuPercent)).padStart(3, " ") + "%"
    readonly property string memoryText: memoryUsedGiB < 0 ? "RAM --" : "RAM " + memoryUsedGiB.toFixed(1).padStart(4, " ") + "G"

    FileView {
        id: cpu
        path: "/proc/stat"
        preload: true
        watchChanges: false
        onLoaded: {
            const parts = text().split("\n", 1)[0].trim().split(/\s+/).slice(1, 9).map(Number);
            if (parts.length !== 8 || parts.some(v => !isFinite(v))) return;
            const total = parts.reduce((sum, value) => sum + value, 0);
            const idle = parts[3] + parts[4];
            if (stats.previousTotal >= 0 && total > stats.previousTotal) {
                stats.cpuPercent = Math.max(0, Math.min(100,
                    100 * (1 - (idle - stats.previousIdle) / (total - stats.previousTotal))));
            }
            stats.previousTotal = total;
            stats.previousIdle = idle;
            stats.samples++;
        }
        onLoadFailed: stats.cpuPercent = -1
    }
    FileView {
        id: memory
        path: "/proc/meminfo"
        preload: true
        watchChanges: false
        onLoaded: {
            const contents = text();
            const total = contents.match(/^MemTotal:\s+(\d+)/m);
            const available = contents.match(/^MemAvailable:\s+(\d+)/m);
            if (!total || !available || Number(total[1]) <= 0) return;
            const used = Math.max(0, Number(total[1]) - Number(available[1]));
            stats.memoryUsedGiB = used / 1048576;
            stats.memoryTotalGiB = Number(total[1]) / 1048576;
            stats.memoryPercent = used / Number(total[1]) * 100;
        }
        onLoadFailed: { stats.memoryUsedGiB = -1; stats.memoryPercent = -1; }
    }
    // One shared low-frequency timer for all monitors. No child processes.
    Timer {
        interval: UPower.onBattery && stats.samples > 1 ? 15000 : 5000
        repeat: true
        running: true
        onTriggered: { cpu.reload(); memory.reload(); }
    }
}
