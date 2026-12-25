// A short message at the lower edge, gone after a few seconds.
import QtQuick

Rectangle {
    id: root
    property string text
    function show(words) { text = words; opacity = 1; y = Qt.binding(() => parent.height - height - 28); gone.restart() }
    z: 100
    x: Math.round((parent.width - width) / 2)
    y: parent.height
    width: Math.min(words.implicitWidth + 44, parent.width - 40)
    height: words.implicitHeight + 26
    radius: 14
    color: Theme.dark ? "#f3f4f8" : "#1b1e25"
    opacity: 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: 180 } }
    Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    Accessible.role: Accessible.AlertMessage
    Accessible.name: text
    Text {
        id: words
        anchors.fill: parent
        anchors.margins: 13
        anchors.leftMargin: 22
        anchors.rightMargin: 22
        text: root.text
        color: Theme.dark ? "#16181d" : "#ffffff"
        wrapMode: Text.WordWrap
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        font.weight: Font.Medium
    }
    MouseArea { anchors.fill: parent; onClicked: root.opacity = 0 }
    Timer { id: gone; interval: Math.max(3500, root.text.length * 70); onTriggered: root.opacity = 0 }
}
