pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell.Services.UPower

ColumnLayout {
    id: view
    required property var services
    readonly property var battery: services.batteryPresent ? services.battery : null
    // The aggregate display device often lacks the physical battery's health.
    readonly property var packs: UPower.devices.values.filter(d => d.ready && d.isLaptopBattery && d.isPresent)
    readonly property var pack: battery?.healthSupported ? battery : packs.length === 1 ? packs[0] : null
    readonly property string health: battery && pack?.healthSupported && pack.healthPercentage > 0
        ? Math.round(pack.healthPercentage) + "%" : ""
    readonly property bool charging: battery?.state === UPowerDeviceState.Charging
    readonly property bool discharging: battery?.state === UPowerDeviceState.Discharging
    readonly property string status: {
        if (!battery) return "Unavailable";
        switch (battery.state) {
        case UPowerDeviceState.Charging: return "Charging";
        case UPowerDeviceState.Discharging: return "Discharging";
        case UPowerDeviceState.FullyCharged: return "Fully charged";
        case UPowerDeviceState.PendingCharge: return "Plugged in, not charging";
        case UPowerDeviceState.PendingDischarge: return "Pending discharge";
        case UPowerDeviceState.Empty: return "Empty";
        default: return "Unknown";
        }
    }
    readonly property string estimate: {
        const seconds = charging ? battery.timeToFull : discharging ? battery.timeToEmpty : 0;
        if (!(seconds > 0) || !isFinite(seconds)) return "";
        const minutes = Math.max(1, Math.round(seconds / 60));
        return (minutes >= 60 ? Math.floor(minutes / 60) + "h " : "") + minutes % 60 + "m";
    }
    readonly property string watts: (charging || discharging) && Math.abs(battery.changeRate) > 0
        ? Math.abs(battery.changeRate).toFixed(1) + " W" : ""
    spacing: 10

    component Reading: RowLayout {
        required property string label
        required property string value
        visible: value !== ""
        Layout.fillWidth: true
        Text {
            Layout.fillWidth: true
            text: parent.label
            color: Theme.muted
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
        Text {
            text: parent.value
            color: Theme.text
            font { family: Theme.font; pixelSize: Theme.fontSize }
        }
    }
    Reading { label: "Charge"; value: view.battery ? view.services.batteryText.replace("BAT ", "") : "" }
    Rectangle {
        Layout.fillWidth: true
        visible: !!view.battery
        implicitHeight: 6
        radius: 3
        color: Theme.border
        Rectangle {
            width: parent.width * Math.max(0, Math.min(1, view.battery?.percentage ?? 0))
            height: parent.height
            radius: 3
            color: Theme.accent
        }
    }
    Reading { label: "Status"; value: view.status }
    Reading { label: view.charging ? "Time to full" : "Time left"; value: view.estimate }
    Reading { label: view.charging ? "Charging power" : "Power draw"; value: view.watts }
    Reading {
        label: "Stored energy"
        value: view.battery?.energyCapacity > 0 && view.battery.energy >= 0
            ? view.battery.energy.toFixed(1) + " / " + view.battery.energyCapacity.toFixed(1) + " Wh" : ""
    }
    Reading { label: "Battery health"; value: view.health }
}
