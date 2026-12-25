import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Network and internet")
    Component.onCompleted: { Network.refresh(); Network.scan() }
    Timer { interval: 4000; running: true; repeat: true; onTriggered: Network.refresh() }
    Timer { interval: 20000; running: true; repeat: true; onTriggered: if (!ask.visible) Network.scan() }
    readonly property bool linked: Network.data.name !== "" || Network.data.cable !== ""
    readonly property var bars: ["none", "weak", "ok", "good", "excellent"]
    property string openNet: ""

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 104
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 18
            Tile { size: 56; tint: root.linked ? (Network.data.online === "full" || Network.data.online === "unknown" ? Theme.ok : Theme.warn) : Theme.faint
                name: Network.data.cable !== "" ? "network-wired-symbolic" : root.linked ? "network-wireless-signal-excellent-symbolic" : "network-offline-symbolic" }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label { text: Network.data.cable !== "" ? qsTr("Connected by cable") : root.linked ? Network.data.name : qsTr("Not connected"); font.pixelSize: 19; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                Label { muted: true; Layout.fillWidth: true
                    text: !root.linked ? qsTr("Choose a network below or plug in a cable") : Network.data.online === "portal" ? qsTr("This network wants you to sign in on a web page first") : Network.data.online === "limited" || Network.data.online === "none" ? qsTr("Connected, but without internet") : qsTr("Internet works") }
            }
            Push { visible: Network.data.online === "portal"; main: true; text: qsTr("Sign in"); onClicked: System.open("xdg-open", ["http://networkcheck.kde.org/"]) }
        }
    }

    Card {
        visible: Network.data.wifi
        Entry {
            icon: "network-wireless-symbolic"
            title: qsTr("WLAN")
            hint: Network.data.on ? qsTr("On") : qsTr("Off")
            Spinner { visible: Network.data.scanning; size: 18; color: Theme.muted }
            Round { visible: Network.data.on && !Network.data.scanning; glyph: "view-refresh-symbolic"; tip: qsTr("Search again"); onClicked: Network.scan() }
            Toggle { on: Network.data.on; name: qsTr("WLAN"); onSwitched: on => Network.setOn(on) }
        }
        Repeater {
            model: Network.data.on ? Network.data.networks : []
            Entry {
                id: net
                required property var modelData
                icon: "network-wireless-signal-" + root.bars[modelData.bars] + "-symbolic"
                title: modelData.name
                hint: Network.data.busy === modelData.name ? qsTr("Connecting …") : modelData.on ? qsTr("Connected") : modelData.known ? qsTr("Saved") + (modelData.secured ? "" : " · " + qsTr("without password")) : modelData.company ? qsTr("Company network") : modelData.secured ? qsTr("Protected") : qsTr("Open – everybody nearby can listen in")
                Glyph { visible: net.modelData.secured; name: "lock-symbolic,object-locked-symbolic"; size: 16; color: Theme.muted }
                Push {
                    visible: !net.modelData.on
                    text: qsTr("Connect")
                    main: true
                    busy: Network.data.busy === net.modelData.name
                    enabled: Network.data.busy === ""
                    onClicked: net.modelData.company && !net.modelData.known ? System.open("systemsettings", ["kcm_networkmanagement"]) : Network.connectTo(net.modelData.name)
                }
                Push { visible: net.modelData.on; text: qsTr("Disconnect"); onClicked: Network.disconnect_() }
            }
        }
        Entry { visible: Network.data.on && Network.data.networks.length === 0; title: Network.data.scanning ? qsTr("Looking for networks …") : qsTr("No networks nearby"); hint: Network.data.scanning ? "" : qsTr("Is the router switched on?") }
    }
    Card {
        visible: !Network.data.wifi && Network.data.ready
        Entry { icon: "network-wireless-disconnected-symbolic"; title: qsTr("No WLAN on this PC"); hint: qsTr("Plug in a network cable – it connects by itself.") }
    }
    Card {
        Entry {
            visible: Network.data.wifi
            icon: "network-flightmode-on-symbolic"
            title: qsTr("Flight mode")
            hint: qsTr("WLAN and Bluetooth off")
            Toggle { on: !Network.data.on && !Bluetooth.data.on; name: qsTr("Flight mode"); onSwitched: on => { Network.setFlight(on); Bluetooth.setOn(!on) } }
        }
        Entry { icon: "network-vpn-symbolic"; title: qsTr("VPN, hotspot and more"); hint: qsTr("All connections with every detail"); link: true; onClicked: System.open("systemsettings", ["kcm_networkmanagement"]) }
        Entry { icon: "network-server-symbolic,network-workgroup-symbolic"; title: qsTr("Proxy"); link: true; onClicked: System.open("systemsettings", ["kcm_proxy"]) }
    }
    Card {
        visible: Network.data.details.length > 0
        title: qsTr("Details of the connection")
        Repeater {
            model: Network.data.details
            Entry { required property var modelData; title: modelData.title; Label { text: modelData.text; muted: true; Layout.maximumWidth: 420; horizontalAlignment: Text.AlignRight; wrapMode: Text.WrapAnywhere } }
        }
    }
    Card {
        visible: Network.data.known.length > 0
        title: qsTr("Saved networks")
        note: qsTr("NovaOS connects with them by itself.")
        Repeater {
            model: Network.data.known
            Entry {
                required property var modelData
                title: modelData.name
                Label { text: qsTr("by itself"); muted: true; font.pixelSize: 12 }
                Toggle { on: modelData.auto; name: qsTr("Connect by itself"); onSwitched: on => Network.setAuto(modelData.uuid, on) }
                Push { text: qsTr("Forget"); bad: true; onClicked: { forget.net = modelData; forget.open() } }
            }
        }
    }

    Sheet {
        id: ask
        property string net
        property bool wrong: false
        title: net
        icon: "network-wireless-symbolic"
        text: wrong ? qsTr("That password was not right. Please try again.") : qsTr("Type in the password of this WLAN. It is often on the router.")
        Field { id: pass; secret: true; placeholderText: qsTr("WLAN password"); Layout.fillWidth: true; onAccepted: if (go.enabled) go.clicked() }
        buttons: [
            Push { text: qsTr("Cancel"); onClicked: ask.close() },
            Push { id: go; text: qsTr("Connect"); main: true; enabled: pass.length >= 8; onClicked: { ask.close(); Network.connectTo(ask.net, pass.text) } }
        ]
        onOpened: pass.forceActiveFocus()
        onClosed: pass.clear()
    }
    Sheet {
        id: forget
        property var net: ({ name: "", uuid: "" })
        title: qsTr("Forget “%1”?").arg(net.name)
        icon: "network-wireless-symbolic"
        tint: Theme.bad
        text: qsTr("NovaOS deletes the password. To connect again you have to type it in again.")
        buttons: [ Push { text: qsTr("Cancel"); onClicked: forget.close() }, Push { text: qsTr("Forget"); bad: true; onClicked: { forget.close(); Network.forget(forget.net.uuid) } } ]
    }
    Connections {
        target: Network
        function onAsked(name, wrong) { ask.net = name; ask.wrong = wrong; ask.open() }
        function onConnected(name) { System.toast(qsTr("Connected to “%1”").arg(name)) }
    }
}
