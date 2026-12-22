// The icons that are in the control center now (network, sound, battery ...) do not have to be
// in the taskbar twice: once, at the first start, they move behind the arrow of the status area.
// What the user set to "always shown" stays, and later changes by the user stay as well.
import QtQuick

Timer {
    property var plasmoid: null
    property int tries: 20
    readonly property var inControlCenter: ["networkmanagement", "volume", "bluetooth", "battery", "brightness",
        "mediacontroller"].map(name => "org.kde.plasma." + name)

    interval: 700
    repeat: true
    running: plasmoid !== null && !plasmoid.configuration.tidied && tries > 0
    onTriggered: {
        tries -= 1;
        for (const applet of plasmoid.containment.applets) {   // the status area may start later
            const settings = applet.internalSystray?.plasmoid?.configuration;
            if (!settings) {
                continue;
            }
            const hidden = Array.from(settings.hiddenItems || []);
            const shown = Array.from(settings.shownItems || []);
            settings.hiddenItems = hidden.concat(inControlCenter.filter(x => !hidden.includes(x) && !shown.includes(x)));
            plasmoid.configuration.tidied = true;
        }
    }
}
