// WLAN, cable and flight mode, through Plasma's NetworkManager module (package plasma-nm).
import QtQuick
import org.kde.networkmanager as NMQt
import org.kde.plasma.networkmanagement as PlasmaNM

Item {
    id: net

    property bool open: false       // the control center is on the screen
    property bool searching: false  // its WLAN page is on the screen: look for networks regularly
    property bool used: false       // the list of networks is only loaded when it is needed

    readonly property bool wifiAvailable: devices.wirelessDeviceAvailable
    readonly property bool flightMode: PlasmaNM.Configuration.airplaneModeEnabled
    readonly property bool wifiOn: enabledConnections.wirelessEnabled && enabledConnections.wirelessHwEnabled && !flightMode
    readonly property bool connecting: icon.connecting
    readonly property bool scanning: handler.scanning
    readonly property bool loginPage: status.connectivity === NMQt.NetworkManager.Portal
    readonly property string iconName: (icon.connectionIcon || "network-wireless-disconnected") + "-symbolic"
    readonly property var networks: list.item
    property string wifiName: ""
    property string cableName: ""

    onOpenChanged: if (open) {
        used = true;
        refreshNames();
    }

    function setWifi(on) {
        if (on && flightMode) {
            setFlightMode(false);
        }
        handler.enableWireless(on);
    }
    function setFlightMode(on) {
        handler.enableAirplaneMode(on);
        PlasmaNM.Configuration.airplaneModeEnabled = on;
    }
    function scan() {
        handler.requestScan();
    }
    function openLoginPage() {
        Qt.openUrlExternally(status.networkCheckUrl);
    }

    // the same rules as Plasma's own network list
    function isConnected(m) { return m.ConnectionState === PlasmaNM.Enums.Activated; }
    function isBusy(m) { return m.ConnectionState === PlasmaNM.Enums.Activating || m.ConnectionState === PlasmaNM.Enums.Deactivating; }
    function isKnown(m) { return !!m.Uuid; }
    function isWireless(m) { return m.Type === PlasmaNM.Enums.Wireless; }
    function isSecured(m) { return isWireless(m) && m.SecurityType !== PlasmaNM.Enums.NoneSecurity && m.SecurityType !== PlasmaNM.Enums.UnknownSecurity && m.SecurityType !== PlasmaNM.Enums.OWE; }
    function needsPassword(m) {
        return !m.Uuid && isWireless(m) && [PlasmaNM.Enums.StaticWep, PlasmaNM.Enums.WpaPsk, PlasmaNM.Enums.Wpa2Psk, PlasmaNM.Enums.SAE].includes(m.SecurityType);
    }
    function passwordOk(m, password) {
        if (m.SecurityType === PlasmaNM.Enums.StaticWep) {
            return [5, 10, 13, 26].includes(password.length);
        }
        return m.SecurityType === PlasmaNM.Enums.SAE ? password.length > 0 : password.length >= 8 && password.length <= 64;
    }
    function connect(m, password) {
        if (isKnown(m)) {
            handler.activateConnection(m.ConnectionPath, m.DevicePath, m.SpecificPath);
        } else if (password) {
            handler.addAndActivateConnection(m.DevicePath, m.SpecificPath, password);
        } else {
            handler.addAndActivateConnection(m.DevicePath, m.SpecificPath);
        }
    }
    function disconnect(m) {
        handler.deactivateConnection(m.ConnectionPath, m.DevicePath);
    }
    // the list must not move while somebody is typing a password
    function hold(row, on) {
        if (networks) {
            networks.setData(networks.index(row, 0), on, PlasmaNM.NetworkModel.DelayModelUpdatesRole);
        }
    }

    function refreshNames() {
        let wifi = "", cable = "";
        const m = networks;
        for (let i = 0; m && i < m.rowCount(); ++i) {
            const ix = m.index(i, 0);
            if (m.data(ix, PlasmaNM.NetworkModel.ConnectionStateRole) !== PlasmaNM.Enums.Activated) {
                continue;
            }
            const type = m.data(ix, PlasmaNM.NetworkModel.TypeRole);
            const name = m.data(ix, PlasmaNM.NetworkModel.NameRole);
            if (type === PlasmaNM.Enums.Wireless) {
                wifi = wifi || name;
            } else if (type === PlasmaNM.Enums.Wired) {
                cable = cable || name;
            }
        }
        wifiName = wifi;
        cableName = cable;
    }

    PlasmaNM.EnabledConnections { id: enabledConnections }
    PlasmaNM.AvailableDevices { id: devices }
    PlasmaNM.NetworkStatus { id: status }
    PlasmaNM.ConnectionIcon {
        id: icon
        connectivity: status.connectivity
    }
    PlasmaNM.Handler { id: handler }

    Loader {
        id: list
        active: net.used
        sourceComponent: PlasmaNM.AppletProxyModel {
            sourceModel: PlasmaNM.NetworkModel {}
        }
        onLoaded: net.refreshNames()
    }
    Connections {
        target: list.item
        function onDataChanged() { names.restart(); }
        function onRowsInserted() { names.restart(); }
        function onRowsRemoved() { names.restart(); }
        function onModelReset() { names.restart(); }
        function onLayoutChanged() { names.restart(); }
    }
    Timer {   // many small changes at once: read the names once
        id: names
        interval: 60
        onTriggered: net.refreshNames()
    }
    Timer {
        interval: 10200
        repeat: true
        triggeredOnStart: true
        running: net.open && net.searching && net.wifiOn
        onTriggered: net.scan()
    }
}
