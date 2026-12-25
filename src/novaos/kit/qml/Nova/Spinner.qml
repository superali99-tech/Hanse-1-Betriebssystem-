import QtQuick

Ring {
    property int size: 20
    implicitWidth: size
    implicitHeight: size
    thick: Math.max(2, size * 0.12)
    turning: visible
    track: Qt.alpha(color, 0.22)
}
