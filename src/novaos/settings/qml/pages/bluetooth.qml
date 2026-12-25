import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Bluetooth and devices")
    Component.onCompleted: { Bluetooth.refresh(); begin.start() }
    Component.onDestruction: Bluetooth.search(false)
    Timer { id: begin; interval: 900; onTriggered: Bluetooth.search(true) }
    Timer { interval: 4000; running: true; repeat: true; onTriggered: Bluetooth.refresh() }

    Card {
        Entry {
            icon: "network-bluetooth-symbolic"
            tint: "#3b82f6"
            title: qsTr("Bluetooth")
            hint: !Bluetooth.data.there ? qsTr("This PC has no Bluetooth") : Bluetooth.data.on ? qsTr("Visible as “%1”").arg(Bluetooth.data.name) : qsTr("Off")
            off: !Bluetooth.data.there
            Toggle { on: Bluetooth.data.on; name: qsTr("Bluetooth"); onSwitched: on => { Bluetooth.setOn(on); if (on) begin.restart() } }
        }
    }
    Card {
        visible: Bluetooth.data.on && Bluetooth.data.mine.length > 0
        title: qsTr("Your devices")
        Repeater {
            model: Bluetooth.data.mine
            Entry {
                id: mine
                required property var modelData
                icon: modelData.icon
                title: modelData.name
                hint: (modelData.on ? qsTr("Connected") : qsTr("Not connected")) + (modelData.battery >= 0 ? "  ·  " + qsTr("Battery %1 %").arg(modelData.battery) : "")
                Push {
                    text: mine.modelData.on ? qsTr("Disconnect") : qsTr("Connect")
                    main: !mine.modelData.on
                    busy: Bluetooth.data.busy === mine.modelData.id
                    enabled: Bluetooth.data.busy === ""
                    onClicked: mine.modelData.on ? Bluetooth.leave(mine.modelData.id) : Bluetooth.connectTo(mine.modelData.id)
                }
                Round { glyph: "user-trash-symbolic"; tip: qsTr("Remove this device"); onClicked: { drop.dev = mine.modelData; drop.open() } }
            }
        }
    }
    Card {
        visible: Bluetooth.data.on
        title: qsTr("Add a device")
        note: qsTr("Put the device into pairing mode – with headphones hold the button until a light flashes.")
        Repeater {
            model: Bluetooth.data.near
            Entry {
                id: near
                required property var modelData
                icon: modelData.icon
                title: modelData.name
                Push { text: qsTr("Pair"); main: true; busy: Bluetooth.data.busy === near.modelData.id; enabled: Bluetooth.data.busy === ""; onClicked: Bluetooth.pair(near.modelData.id) }
            }
        }
        Entry {
            title: Bluetooth.data.searching ? qsTr("Looking for devices …") : qsTr("Search is over")
            Spinner { visible: Bluetooth.data.searching; size: 18; color: Theme.accent }
            Push { visible: !Bluetooth.data.searching; text: qsTr("Search again"); onClicked: Bluetooth.search(true) }
        }
    }
    Card {
        title: qsTr("Other devices")
        Entry { icon: "input-mouse-symbolic"; tint: "#64748b"; title: qsTr("Mouse and touchpad"); hint: qsTr("Speed, scrolling, size of the pointer"); link: true; onClicked: window.open("mouse") }
        Entry { icon: "input-keyboard-symbolic"; tint: "#64748b"; title: qsTr("Keyboard"); hint: qsTr("Layout and language"); link: true; onClicked: window.open("time") }
        Entry { icon: "printer-symbolic"; tint: "#0f9ca6"; title: qsTr("Printers"); hint: qsTr("Add a printer, see what is being printed"); link: true; onClicked: System.open("systemsettings", ["kcm_printer_manager"]) }
        Entry { icon: "input-tablet-symbolic"; tint: "#ee7b22"; title: qsTr("Drawing tablet and game controller"); link: true; onClicked: System.open("systemsettings", ["kcm_tablet"]) }
    }
    Sheet {
        id: drop
        property var dev: ({ name: "", id: "" })
        title: qsTr("Remove “%1”?").arg(dev.name)
        icon: "network-bluetooth-symbolic"
        tint: Theme.bad
        text: qsTr("It no longer connects with this PC until you pair it again.")
        buttons: [ Push { text: qsTr("Cancel"); onClicked: drop.close() }, Push { text: qsTr("Remove"); bad: true; onClicked: { drop.close(); Bluetooth.forget(drop.dev.id) } } ]
    }
}
