// A round button with only a sign; "tip" says what it does.
import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: root
    property string glyph
    property string tip
    property bool on: false
    property color ink: on ? Theme.onAccent : Theme.text
    property int size: 36
    implicitWidth: size
    implicitHeight: size
    hoverEnabled: true
    Accessible.name: tip
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: height / 2
        color: root.on ? (root.hovered ? Qt.lighter(Theme.accent, 1.1) : Theme.accent)
                       : root.down ? Theme.press : root.hovered ? Theme.field : "transparent"
        border.width: root.visualFocus ? 2 : 0
        border.color: Theme.accent
    }
    contentItem: Item { Glyph { anchors.centerIn: parent; name: root.glyph; size: Math.round(root.size * 0.5); color: root.ink; opacity: root.enabled ? 1 : 0.4 } }
    T.ToolTip {
        id: help
        visible: root.hovered && root.tip !== ""
        delay: 600
        y: root.height + 6
        x: Math.round((root.width - width) / 2)
        padding: 8
        implicitWidth: contentItem.implicitWidth + 16
        implicitHeight: contentItem.implicitHeight + 14
        margins: 6
        contentItem: Text { text: root.tip; color: Theme.text; font.pixelSize: 12 }
        background: Rectangle { radius: 8; color: Theme.field; border.width: 1; border.color: Theme.line }
    }
}
