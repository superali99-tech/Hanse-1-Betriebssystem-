// One page of the welcome window: comes from the right, goes to the left.
import QtQuick

Item {
    id: root
    property int number: 0
    property int at: 0
    readonly property bool open: number === at
    anchors.fill: parent
    enabled: open
    visible: opacity > 0.01
    opacity: open ? 1 : 0
    transform: Translate { x: root.open ? 0 : root.number > root.at ? 60 : -60; Behavior on x { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } } }
    Behavior on opacity { NumberAnimation { duration: 200 } }
}
