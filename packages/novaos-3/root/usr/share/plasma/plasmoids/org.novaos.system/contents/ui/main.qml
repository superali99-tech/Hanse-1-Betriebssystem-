// NovaOS 3: processor, memory and disk at a glance, for the desktop. One small widget instead of
// two system monitor widgets of Plasma, which stay empty after the first login and grow by themselves.
import QtQuick
import QtQuick.Layouts
import org.kde.ksysguard.sensors as Sensors
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    readonly property bool german: String(Qt.locale().uiLanguages[0] || Qt.locale().name).startsWith("de")
    function tr(de, en) { return german ? de : en; }
    function gb(bytes) {
        const n = Number(bytes || 0) / 1073741824;
        return n.toLocaleString(Qt.locale(), "f", n < 100 ? 1 : 0);
    }
    function amount(used, total) {
        return Number(total.value) > 0 ? tr("%1 von %2 GB", "%1 of %2 GB").arg(gb(used.value)).arg(gb(total.value)) : "";
    }

    component Value: Sensors.Sensor { updateRateLimit: 2000 }
    Value { id: cpu; sensorId: "cpu/all/usage" }
    Value { id: cores; sensorId: "cpu/all/coreCount" }
    Value { id: memory; sensorId: "memory/physical/usedPercent" }
    Value { id: memoryUsed; sensorId: "memory/physical/used" }
    Value { id: memoryTotal; sensorId: "memory/physical/total" }
    Value { id: disk; sensorId: "disk/all/usedPercent" }
    Value { id: diskUsed; sensorId: "disk/all/used" }
    Value { id: diskTotal; sensorId: "disk/all/total" }

    P5Support.DataSource {
        id: runner
        property int count: 0
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
        function open(what) {
            if (!opening.running) {
                opening.start();
                connectSource("/usr/libexec/novaos/nova-quick " + what + " #" + (++count));
            }
        }
    }
    Timer { id: opening; interval: 1500 }   // a double click opens one window

    Plasmoid.icon: "utilities-system-monitor"
    Plasmoid.backgroundHints: PlasmaCore.Types.StandardBackground | PlasmaCore.Types.ConfigurableBackground
    preferredRepresentation: fullRepresentation
    Component.onCompleted: Plasmoid.removeInternalAction("configure")   // nothing to set up

    fullRepresentation: RowLayout {
        Layout.minimumWidth: 280
        Layout.minimumHeight: 130
        Layout.preferredWidth: 440
        Layout.preferredHeight: 170
        spacing: 4

        Ring {
            title: root.tr("Prozessor", "Processor")
            detail: cores.value > 0 ? root.tr("%1 Kerne", "%1 cores").arg(cores.value) : ""
            value: cpu.value
            tint: "#7c5cff"
            onActivated: runner.open("tasks")
        }
        Ring {
            title: root.tr("Speicher", "Memory")
            detail: root.amount(memoryUsed, memoryTotal)
            value: memory.value
            warnAt: 90
            tint: "#1fa2ff"
            onActivated: runner.open("tasks")
        }
        Ring {
            visible: Number(diskTotal.value) > 0
            title: root.tr("Festplatte", "Disk")
            detail: root.amount(diskUsed, diskTotal)
            value: disk.value
            warnAt: 90
            tint: "#e052c8"
            onActivated: runner.open("disk")
        }
    }
}
