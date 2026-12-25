// Two to four choices side by side: choices = [{ value, text, icon }].
import QtQuick

Rectangle {
    id: root
    property var choices: []
    property var at
    signal picked(var value)
    implicitWidth: row.implicitWidth + 6
    implicitHeight: 38
    radius: 11
    color: Theme.field
    border.width: 1
    border.color: Theme.line
    Row {
        id: row
        x: 3
        y: 3
        Repeater {
            model: root.choices
            Rectangle {
                id: part
                required property var modelData
                readonly property bool on: modelData.value === root.at
                width: inside.implicitWidth + 28
                height: 32
                radius: 9
                color: on ? Theme.accent : area.containsMouse ? Theme.hover : "transparent"
                border.width: activeFocus ? 2 : 0
                border.color: Theme.text
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.text
                Accessible.checked: on
                Keys.onSpacePressed: root.picked(modelData.value)
                Keys.onReturnPressed: root.picked(modelData.value)
                Behavior on color { ColorAnimation { duration: 110 } }
                Row {
                    id: inside
                    anchors.centerIn: parent
                    spacing: 7
                    Glyph { name: part.modelData.icon ?? ""; size: 16; color: part.on ? Theme.onAccent : Theme.text; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: part.modelData.text; color: part.on ? Theme.onAccent : Theme.text; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea {
                    id: area
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: if (!part.on) root.picked(part.modelData.value)
                }
            }
        }
    }
}
