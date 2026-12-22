// NovaOS 3 "Kontrollzentrum": WLAN, Bluetooth, sound, brightness and more in one place.
// A pill in the taskbar (CompactPill) opens the glass panel (ControlPanel).
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    readonly property bool german: String(Qt.locale().uiLanguages[0] || Qt.locale().name).startsWith("de")
    function tr(de, en) { return german ? de : en; }

    // Every part is a file of its own: if a module is missing on a computer, only its tile
    // disappears and everything else keeps working.
    readonly property var net: netLoader.item
    readonly property var bt: btLoader.item
    readonly property var audio: audioLoader.item
    readonly property var display: displayLoader.item
    readonly property var battery: batteryLoader.item
    readonly property var power: powerLoader.item
    readonly property var quiet: quietLoader.item
    readonly property var media: mediaLoader.item
    readonly property var session: sessionLoader.item
    readonly property var runner: runnerLoader.item
    readonly property string helper: "/usr/libexec/novaos/nova-quick"

    readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark

    function close() { expanded = false; }
    function start(command) {   // an app or a tool: close first, it must not be in the way
        close();
        if (runner) {
            runner.run(command);
        }
    }

    Loader {
        id: netLoader
        source: "services/Network.qml"
        onLoaded: item.open = Qt.binding(() => root.expanded)
    }
    Loader { id: btLoader; source: "services/Bluetooth.qml" }
    Loader { id: audioLoader; source: "services/Audio.qml" }
    Loader { id: displayLoader; source: "services/Display.qml" }
    Loader { id: batteryLoader; source: "services/Battery.qml" }
    Loader { id: powerLoader; source: "services/Power.qml" }
    Loader { id: quietLoader; source: "services/Quiet.qml" }
    Loader { id: mediaLoader; source: "services/Media.qml" }
    Loader { id: sessionLoader; source: "services/Session.qml" }
    Loader { id: runnerLoader; source: "services/Runner.qml" }
    Loader {
        source: "services/StatusArea.qml"
        onLoaded: item.plasmoid = Plasmoid
    }

    Plasmoid.icon: "configure"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    toolTipMainText: tr("Kontrollzentrum", "Control center")
    toolTipSubText: {
        const lines = [];
        if (net && (net.wifiName || net.cableName)) {
            lines.push(net.wifiName ? "WLAN: " + net.wifiName : tr("Mit Kabel verbunden", "Connected by cable"));
        }
        if (audio && audio.available) {
            lines.push(audio.muted ? tr("Ton aus", "Sound off") : tr("Lautstärke", "Volume") + ": " + audio.percent + " %");
        }
        if (battery && battery.available) {
            lines.push(tr("Akku", "Battery") + ": " + battery.percent + " %");
        }
        return lines.join("\n");
    }

    // a popup of its own also on the desktop - never drawn directly into the panel
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: true
    compactRepresentation: CompactPill { cc: root }
    fullRepresentation: ControlPanel { cc: root }

    Component.onCompleted: Plasmoid.removeInternalAction("configure")   // nothing to set up
}
