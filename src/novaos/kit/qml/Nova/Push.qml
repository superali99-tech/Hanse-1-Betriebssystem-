// A button with text. "main": the one thing to do here; "bad": it takes something away; "glass": on a picture.
import QtQuick
import QtQuick.Templates as T

T.Button {
    id: root
    property bool main: false
    property bool bad: false
    property bool flat2: false
    property bool glass: false
    property string glyph
    property bool busy: false
    implicitWidth: row.implicitWidth + 34
    implicitHeight: 36
    enabled: !busy
    hoverEnabled: true
    font.weight: Font.DemiBold
    Accessible.name: text
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: 10
        opacity: root.enabled || root.busy ? 1 : 0.45
        color: root.main ? (root.down ? Qt.darker(Theme.accent, 1.18) : root.hovered ? Qt.lighter(Theme.accent, 1.1) : Theme.accent)
             : root.glass ? Qt.rgba(1, 1, 1, root.down ? 0.30 : root.hovered ? 0.24 : 0.15)
             : root.flat2 && !root.hovered && !root.down ? "transparent"
             : root.down ? Theme.press : root.hovered ? Qt.tint(Theme.field, Qt.alpha(Theme.text, 0.06)) : Theme.field
        border.width: root.visualFocus ? 2 : root.main || root.flat2 || root.glass ? 0 : 1
        border.color: root.visualFocus ? (root.glass ? "#ffffff" : root.main ? Theme.text : Theme.accent) : Theme.line
        Behavior on color { ColorAnimation { duration: 90 } }
    }
    contentItem: Item {
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            readonly property color ink: root.glass ? "#ffffff" : root.main ? Theme.onAccent : root.bad ? Theme.bad : Theme.text
            Spinner { visible: root.busy; size: 16; color: row.ink; anchors.verticalCenter: parent.verticalCenter }
            Glyph { visible: root.glyph !== "" && !root.busy; name: root.glyph; size: 16; color: row.ink; anchors.verticalCenter: parent.verticalCenter }
            Text {
                text: root.text
                font: root.font
                color: row.ink
                opacity: root.enabled || root.busy ? 1 : 0.6
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
