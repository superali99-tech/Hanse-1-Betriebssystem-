import QtQuick
import Nova

Page {
    title: qsTr("Apps")
    Component.onCompleted: Apps.refresh()
    Card {
        Entry { icon: "view-list-icons-symbolic"; tint: "#ee7b22"; title: qsTr("Installed apps"); hint: Apps.data.installed.length ? qsTr("%1 apps – open or remove them").arg(Apps.data.installed.length) : ""; link: true; onClicked: window.open("installed") }
        Entry { icon: "emblem-default-symbolic"; tint: "#2f9e5b"; title: qsTr("Default apps"); hint: qsTr("What opens links, pictures, music and videos"); link: true; onClicked: window.open("defaults") }
        Entry { icon: "media-playback-start-symbolic"; tint: "#2f7bf6"; title: qsTr("Autostart"); hint: qsTr("What starts when you sign in"); link: true; onClicked: window.open("autostart") }
    }
    Card {
        Entry { leading: Glyph { name: "nova-store"; size: 36 } title: qsTr("Nova Store"); hint: qsTr("Get new apps"); link: true; onClicked: System.open("nova-store") }
        Entry { icon: "system-software-update-symbolic"; tint: "#2f7bf6"; title: qsTr("Update apps"); hint: qsTr("Together with NovaOS in one place"); link: true; onClicked: window.open("update") }
    }
}
