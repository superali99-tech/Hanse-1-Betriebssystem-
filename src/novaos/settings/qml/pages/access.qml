import QtQuick
import Nova

Page {
    title: qsTr("Ease of use")
    hint: qsTr("Easier to see, to hear and to use")
    Component.onCompleted: { Access.refresh(); Pointer.refresh() }
    Card {
        title: qsTr("Seeing")
        Entry { title: qsTr("Size of the text"); hint: qsTr("In all apps"); Segments { at: Access.data.text; choices: [{ value: 100, text: qsTr("Normal") }, { value: 110, text: "110 %" }, { value: 125, text: "125 %" }, { value: 150, text: "150 %" }]; onPicked: v => Access.setText(v) } }
        Entry { title: qsTr("Size of the pointer"); Segments { at: Pointer.data.size; choices: [{ value: 24, text: qsTr("Normal") }, { value: 36, text: qsTr("Large") }, { value: 48, text: qsTr("Very large") }]; onPicked: v => Pointer.setSize(v) } }
        Entry { title: qsTr("Everything larger"); hint: qsTr("The scale of the screen"); link: true; onClicked: window.open("display") }
        Entry { icon: "zoom-in-symbolic"; title: qsTr("Magnifier"); hint: qsTr("Windows key and plus enlarges the screen, Windows key and minus makes it smaller again") }
    }
    Card {
        title: qsTr("Movement")
        Entry { title: qsTr("Fewer animations"); hint: qsTr("Windows open at once – calmer, and faster on old computers"); Toggle { on: Access.data.calm; name: qsTr("Fewer animations"); onSwitched: on => Access.setCalm(on) } }
    }
    Card {
        title: qsTr("Keyboard and hearing")
        Entry { icon: "preferences-desktop-accessibility-symbolic,configure"; title: qsTr("Sticky keys, visible signal, screen reader"); hint: qsTr("Opens the page of the desktop"); link: true; onClicked: System.open("systemsettings", ["kcm_access"]) }
    }
}
