// The picture of the user, or the first letter of the name.
import QtQuick
import Nova

Rectangle {
    id: root
    property int size: 44
    width: size
    height: size
    implicitWidth: size
    implicitHeight: size
    radius: size / 2
    gradient: Gradient {
        GradientStop { position: 0; color: Qt.lighter(Theme.accent, 1.25) }
        GradientStop { position: 1; color: Qt.darker(Theme.accent, 1.2) }
    }
    Text {
        anchors.centerIn: parent
        visible: face.status !== Image.Ready
        text: Account.data.name.charAt(0).toUpperCase()
        color: "#ffffff"
        font.pixelSize: Math.round(root.size * 0.44)
        font.weight: Font.Bold
    }
    Picture { id: face; anchors.fill: parent; path: Account.data.picture; radius: root.size / 2 }
}
