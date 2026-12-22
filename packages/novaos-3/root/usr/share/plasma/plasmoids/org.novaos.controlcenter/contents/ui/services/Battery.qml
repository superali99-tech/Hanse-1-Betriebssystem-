// Charge of the built-in battery (package plasma-workspace).
import QtQuick
import org.kde.plasma.private.battery

QtObject {
    id: battery

    readonly property bool available: model.hasInternalBatteries && model.hasCumulative
    readonly property int percent: model.percent
    readonly property bool pluggedIn: model.pluggedIn
    readonly property bool charging: model.pluggedIn && model.state === BatteryControlModel.Charging
    readonly property int minutes: Math.round(Number(model.smoothedRemainingMsec || model.remainingMsec || 0) / 60000)
    readonly property string iconName: {
        const level = Math.round(Math.max(0, Math.min(100, percent)) / 10) * 10;
        return "battery-" + String(level).padStart(3, "0") + (pluggedIn ? "-charging" : "") + "-symbolic";
    }

    readonly property BatteryControlModel model: BatteryControlModel {}
}
