// An icon of the system. With "color" the whole icon gets that one colour.
import QtQuick
import QtQuick.Window

Image {
    id: root
    property string name
    property int size: 20
    property var color: null
    width: size
    height: size
    sourceSize: Qt.size(Math.round(size * Screen.devicePixelRatio), Math.round(size * Screen.devicePixelRatio))
    source: name === "" ? "" : "image://icon/" + encodeURIComponent(name)
                               + (color ? "?color=" + Qt.color(color).toString().slice(-6) : "")
    visible: name !== ""
    smooth: true
}
