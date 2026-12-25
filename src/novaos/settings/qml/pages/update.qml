import QtQuick
import Nova

Page {
    title: qsTr("NovaOS Update")
    Card { Entry { icon: "system-software-update-symbolic"; title: qsTr("Search for updates"); link: true; onClicked: System.open("nova-updates") } }
}
