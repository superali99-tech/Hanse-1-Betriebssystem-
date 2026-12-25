import QtQuick
import Nova

Page {
    title: qsTr("Neo AI")
    Card { Entry { icon: "nova-neo-symbolic"; title: qsTr("Open Neo AI"); link: true; onClicked: System.open("nova-neo") } }
}
