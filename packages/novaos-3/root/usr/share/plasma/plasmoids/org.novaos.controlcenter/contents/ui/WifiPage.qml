// Networks: choose one, enter the password, done.
import QtQuick
import QtQuick.Layouts
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras

ListPage {
    id: page

    readonly property var net: cc.net
    title: net.wifiAvailable ? "WLAN" : "Internet"
    hasSwitch: net.wifiAvailable
    switchOn: net.wifiOn
    onSwitched: on => net.setWifi(on)
    message: list.count > 0 ? "" : net.flightMode ? cc.tr("Der Flugmodus ist an.", "Flight mode is on.")
        : net.wifiAvailable && !net.wifiOn ? cc.tr("WLAN ist ausgeschaltet.", "WLAN is switched off.")
        : net.wifiAvailable ? cc.tr("Suche nach Netzwerken …", "Searching for networks …")
        : cc.tr("Keine Verbindung gefunden. Ist das Netzwerkkabel eingesteckt?", "No connection found. Is the network cable plugged in?")
    linkText: net.loginPage ? cc.tr("Im Netzwerk anmelden", "Sign in to the network") : cc.tr("Netzwerk-Einstellungen", "Network settings")
    onLinkClicked: {
        cc.close();
        if (net.loginPage) {
            net.openLoginPage();
        } else {
            KCMUtils.KCMLauncher.openSystemSettings("kcm_networkmanagement");
        }
    }

    ListView {
        id: list
        anchors.fill: parent
        model: page.net.networks
        spacing: 2
        boundsBehavior: Flickable.StopAtBounds
        currentIndex: -1
        PlasmaComponents.ScrollBar.vertical: PlasmaComponents.ScrollBar {}

        delegate: Column {
            id: entry
            required property var model
            required property int index
            property bool asking: false
            readonly property bool connected: page.net.isConnected(model)
            readonly property bool busy: page.net.isBusy(model)

            width: ListView.view.width

            function ask(on) {
                asking = on;
                page.net.hold(index, on);
                field.focus = on;   // a hidden field would swallow the Escape key
                (on ? field : line).forceActiveFocus();
            }
            function go() {
                if (page.net.passwordOk(model, field.text)) {
                    page.net.connect(model, field.text);
                    field.text = "";
                    ask(false);
                }
            }
            Component.onDestruction: if (asking) { page.net.hold(index, false); }

            ListRow {
                id: line
                width: parent.width
                iconName: page.net.isWireless(entry.model) ? entry.model.ConnectionIcon + "-symbolic" : "network-wired-symbolic"
                text: entry.model.ItemUniqueName
                subtitle: entry.connected ? page.cc.tr("Verbunden", "Connected")
                    : entry.busy ? page.cc.tr("Verbinden …", "Connecting …")
                    : page.net.isKnown(entry.model) ? page.cc.tr("Gespeichert", "Saved")
                    : !page.net.isWireless(entry.model) ? "" : page.net.isSecured(entry.model) ? page.cc.tr("Mit Passwort", "With password") : page.cc.tr("Offen, ohne Passwort", "Open, no password")
                sign: entry.connected ? "network-disconnect-symbolic" : page.net.isSecured(entry.model) ? "object-locked-symbolic" : ""
                on: entry.connected
                busy: entry.busy
                onClicked: {
                    if (entry.connected || entry.busy) {
                        page.net.disconnect(entry.model);
                    } else if (page.net.needsPassword(entry.model)) {
                        entry.ask(!entry.asking);
                    } else {
                        page.net.connect(entry.model, "");
                    }
                }
            }
            RowLayout {
                x: 10
                width: parent.width - 20
                height: entry.asking ? 50 : 0
                visible: entry.asking
                spacing: 8
                PlasmaExtras.PasswordField {
                    id: field
                    Layout.fillWidth: true
                    implicitHeight: 38
                    leftPadding: 16
                    placeholderText: page.cc.tr("WLAN-Passwort", "WLAN password")
                    background: Rectangle {
                        radius: height / 2
                        color: Qt.alpha(Kirigami.Theme.textColor, 0.07)
                        border.width: field.activeFocus ? 2 : 1
                        border.color: field.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.15)
                    }
                    onAccepted: entry.go()
                    Keys.onEscapePressed: entry.ask(false)
                }
                RoundLink {
                    on: true
                    text: page.cc.tr("Verbinden", "Connect")
                    enabled: page.net.passwordOk(entry.model, field.text)
                    onClicked: entry.go()
                }
            }
        }
    }
}
