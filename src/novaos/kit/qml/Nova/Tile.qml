// The coloured square with a white sign in front of an entry.
import QtQuick

Rectangle {
    id: root
    property string name
    property color tint: Theme.accent
    property int size: 36
    width: size
    height: size
    implicitWidth: size
    implicitHeight: size
    radius: size * 0.3
    gradient: Gradient {
        GradientStop { position: 0; color: Qt.lighter(root.tint, 1.16) }
        GradientStop { position: 1; color: Qt.darker(root.tint, 1.12) }
    }
    Glyph { anchors.centerIn: parent; name: root.name; size: Math.round(root.size * 0.56); color: "#ffffff" }
}
