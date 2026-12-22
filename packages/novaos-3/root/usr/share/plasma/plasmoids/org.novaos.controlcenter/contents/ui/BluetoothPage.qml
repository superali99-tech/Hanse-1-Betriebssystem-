// Paired Bluetooth devices: a click connects or disconnects.
import QtQuick
import org.kde.plasma.components as PlasmaComponents

ListPage {
    id: page

    readonly property var bt: cc.bt
    title: "Bluetooth"
    hasSwitch: true
    switchOn: bt.on
    onSwitched: on => bt.setOn(on)
    message: !bt.on ? cc.tr("Bluetooth ist ausgeschaltet.", "Bluetooth is switched off.")
        : bt.paired.length === 0 ? cc.tr("Noch kein Gerät gekoppelt.", "No device paired yet.") : ""
    linkText: bt.on ? cc.tr("Neues Gerät koppeln", "Pair a new device") : ""
    onLinkClicked: cc.start(cc.helper + " pair")

    ListView {
        anchors.fill: parent
        visible: page.bt.on
        model: page.bt.paired
        spacing: 2
        boundsBehavior: Flickable.StopAtBounds
        PlasmaComponents.ScrollBar.vertical: PlasmaComponents.ScrollBar {}

        delegate: ListRow {
            id: row
            required property var modelData
            property bool waiting: false
            width: ListView.view.width
            iconName: (modelData.icon || "network-bluetooth") + "-symbolic"
            text: modelData.name
            subtitle: waiting ? page.cc.tr("Einen Moment …", "One moment …")
                : !modelData.connected ? page.cc.tr("Nicht verbunden", "Not connected")
                : page.cc.tr("Verbunden", "Connected") + (modelData.battery ? " · " + page.cc.tr("Akku ", "battery ") + modelData.battery.percentage + " %" : "")
            on: modelData.connected
            busy: waiting
            onOnChanged: waiting = false
            onClicked: {
                waiting = true;
                giveUp.restart();
                page.bt.toggleDevice(modelData);
            }
            Timer {
                id: giveUp
                interval: 12000
                onTriggered: row.waiting = false
            }
        }
    }
}
