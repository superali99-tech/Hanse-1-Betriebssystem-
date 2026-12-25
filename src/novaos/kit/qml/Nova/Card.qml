// A group of entries on one surface; lines between them.
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root
    property string title
    property string note
    property int pad: 0
    default property alias content: inner.data
    Layout.fillWidth: true
    spacing: 8

    Label {
        visible: root.title !== ""
        text: root.title
        strong: true
        muted: true
        font.pixelSize: 13
        Layout.leftMargin: 4
        Layout.fillWidth: true
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: inner.implicitHeight + 2 * root.pad
        radius: 14
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        ColumnLayout {
            id: inner
            x: root.pad
            y: root.pad
            width: parent.width - 2 * root.pad
            spacing: 0
        }
    }
    Label {
        visible: root.note !== ""
        text: root.note
        muted: true
        font.pixelSize: 12
        Layout.leftMargin: 4
        Layout.fillWidth: true
    }
}
