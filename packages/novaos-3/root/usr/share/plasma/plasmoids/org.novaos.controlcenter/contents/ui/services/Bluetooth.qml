// Bluetooth on/off and the paired devices (BluezQt).
import QtQuick
import org.kde.bluezqt as BluezQt

QtObject {
    id: bt

    readonly property var manager: BluezQt.Manager
    readonly property bool available: manager.bluetoothBlocked || manager.adapters.length > 0
    readonly property bool on: manager.bluetoothOperational
    readonly property var connected: manager.connectedDevices
    readonly property string iconName: connected.length > 0 ? "network-bluetooth-activated-symbolic"
        : on ? "network-bluetooth-symbolic" : "network-bluetooth-inactive-symbolic"
    property int changes: 0   // devices came, went or changed

    readonly property var paired: {
        changes;
        const all = [];
        for (let i = 0; i < manager.devices.length; ++i) {
            if (manager.devices[i].paired) {
                all.push(manager.devices[i]);
            }
        }
        return all.sort((a, b) => (b.connected - a.connected) || String(a.name).localeCompare(b.name));
    }

    function setOn(value) {
        manager.bluetoothBlocked = !value;
        for (let i = 0; i < manager.adapters.length; ++i) {
            manager.adapters[i].powered = value;
        }
    }
    function toggleDevice(device) {
        if (device.connected) {
            device.disconnectFromDevice();
        } else {
            device.connectToDevice();
        }
    }

    readonly property Connections watch: Connections {
        target: bt.manager
        function onDeviceAdded() { bt.changes++; }
        function onDeviceRemoved() { bt.changes++; }
        function onDeviceChanged() { bt.changes++; }
    }
}
