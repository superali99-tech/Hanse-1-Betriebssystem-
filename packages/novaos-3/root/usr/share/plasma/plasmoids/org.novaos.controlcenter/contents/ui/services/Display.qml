// Brightness of the screens and the night light (package powerdevil, KWin).
import QtQuick
import org.kde.plasma.private.brightnesscontrolplugin

QtObject {
    id: display

    readonly property bool brightnessAvailable: screens.isBrightnessAvailable
    readonly property var displays: screens.displays
    function setBrightness(name, value) {
        screens.setBrightness(name, Math.round(value));
    }

    // 3 = always warm ("constant"): what the switch in the control center uses. A schedule that
    // was set in the settings stays: then the switch only pauses it.
    readonly property int always: 3
    readonly property bool nightAvailable: night.available
    readonly property bool nightScheduled: night.enabled && night.mode !== always
    readonly property bool nightOn: night.enabled && !night.inhibited
    readonly property bool nightActive: nightOn && night.running && night.currentTemperature < 6500
    function pauseNight() {
        night.toggleInhibition();
    }

    readonly property NightLightControl night: NightLightControl {}
    readonly property ScreenBrightnessControl screens: ScreenBrightnessControl {
        isSilent: true   // the slider shows the value, no extra bubble in the middle of the screen
    }
}
