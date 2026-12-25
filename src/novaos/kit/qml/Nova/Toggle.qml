// On or off. The system decides: "on" is what it says, "switched" is the wish.
import QtQuick
import QtQuick.Templates as T

T.Switch {
    id: root
    property bool on: false
    property string name
    signal switched(bool on)
    implicitWidth: 46
    implicitHeight: 28
    hoverEnabled: true
    checked: on
    Accessible.name: name
    onToggled: { const wish = checked; switched(wish); checked = Qt.binding(() => root.on) }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    indicator: Rectangle {
        width: 46
        height: 26
        y: 1
        radius: 13
        opacity: root.enabled ? 1 : 0.45
        color: root.checked ? Theme.accent : Theme.field
        border.width: root.visualFocus ? 2 : 1
        border.color: root.visualFocus ? Theme.text : root.checked ? Theme.accent : Theme.faint
        Behavior on color { ColorAnimation { duration: 120 } }
        Rectangle {
            readonly property int d: root.down ? 20 : root.hovered ? 19 : 18
            width: d
            height: d
            radius: d / 2
            x: root.checked ? parent.width - width - (26 - d) / 2 : (26 - d) / 2
            y: (26 - d) / 2
            color: root.checked ? "#ffffff" : Theme.muted
            Behavior on x { NumberAnimation { duration: 130; easing.type: Easing.OutCubic } }
        }
    }
}
