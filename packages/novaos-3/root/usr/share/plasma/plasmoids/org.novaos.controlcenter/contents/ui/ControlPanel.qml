// The glass panel: the start page with everything, and pages for WLAN, Bluetooth and sound.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

FocusScope {
    id: panel

    required property var cc
    property string page: ""   // "" = start page, else wifi / bluetooth / sound
    readonly property int pad: 6

    implicitWidth: 384
    implicitHeight: home.implicitHeight + 2 * pad
    Layout.preferredWidth: implicitWidth
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredHeight: implicitHeight
    Layout.minimumHeight: implicitHeight
    Layout.maximumHeight: implicitHeight
    focus: true
    clip: true

    function show(name) {
        pageLoader.setSource("");
        page = name;
        pageLoader.setSource({ wifi: "WifiPage.qml", bluetooth: "BluetoothPage.qml", sound: "SoundPage.qml" }[name], { cc: panel.cc });
    }
    function back() {
        page = "";
        home.forceActiveFocus();
    }

    Keys.onEscapePressed: event => {
        if (page !== "") {
            back();
        } else {
            cc.close();
        }
        event.accepted = true;
    }
    Connections {
        target: panel.cc
        function onExpandedChanged() {
            if (panel.cc.expanded) {
                reset.stop();
            } else {
                reset.restart();
            }
        }
    }
    Timer {   // next time the start page again (after the closing animation)
        id: reset
        interval: 400
        onTriggered: {
            panel.page = "";
            pageLoader.setSource("");
        }
    }
    Binding {
        target: panel.cc.net
        property: "searching"
        value: panel.page === "wifi"
        when: panel.cc.net !== null
    }

    HomePage {
        id: home
        cc: panel.cc
        x: panel.pad + (panel.page === "" ? 0 : -60)
        y: panel.pad
        width: panel.width - 2 * panel.pad
        focus: true
        enabled: panel.page === ""
        opacity: panel.page === "" ? 1 : 0   // stays "visible": the size of the panel comes from it
        onOpen: name => panel.show(name)
        Behavior on x { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }
    Loader {
        id: pageLoader
        x: panel.pad + (panel.page === "" ? 80 : 0)
        y: panel.pad
        width: panel.width - 2 * panel.pad
        height: panel.height - 2 * panel.pad
        enabled: panel.page !== ""
        opacity: panel.page === "" ? 0 : 1
        visible: opacity > 0
        onLoaded: item.forceActiveFocus()
        Behavior on x { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }
    Connections {
        target: pageLoader.item
        ignoreUnknownSignals: true
        function onBack() { panel.back(); }
    }
}
