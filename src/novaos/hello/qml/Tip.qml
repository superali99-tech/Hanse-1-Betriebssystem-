// A card on the last page: sign, title, one sentence, and a button if there is something to open.
import QtQuick
import QtQuick.Layouts
import Nova

Rectangle {
    id: root
    property string icon
    property string title
    property string text
    property string action
    signal opened()
    Layout.fillWidth: true
    Layout.preferredWidth: 1
    implicitHeight: 118
    radius: 14
    color: Theme.card
    border.color: Theme.line
    Glyph { id: sign; x: 18; y: 20; name: root.icon; size: 44 }
    Column {
        anchors { left: sign.right; leftMargin: 16; right: parent.right; rightMargin: 16; top: parent.top; topMargin: 18 }
        spacing: 4
        Label { width: parent.width; text: root.title; strong: true; font.pixelSize: 16; elide: Text.ElideRight }
        Label { width: parent.width; text: root.text; muted: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
        Item { width: 1; height: 1 }
    }
    Push { visible: root.action !== ""; anchors { right: parent.right; bottom: parent.bottom; margins: 12 } text: root.action; onClicked: root.opened() }
}
