// A picture file that fills its place, with round corners.
import QtQuick
import QtQuick.Window

Image {
    id: root
    property string path
    property real radius: 12
    readonly property real k: Screen.devicePixelRatio
    asynchronous: true
    cache: false
    sourceSize: Qt.size(Math.round(width * k), Math.round(height * k))
    source: path === "" || width < 1 || height < 1 ? "" : System.picture(path) + "?r=" + Math.round(radius * k)
    opacity: status === Image.Ready ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: 160 } }
}
