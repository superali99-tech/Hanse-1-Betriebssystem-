// How full something is: parts = [{ share: 0..1, color }] or just "value".
import QtQuick

Rectangle {
    id: root
    property real value: 0
    property var parts: [{ share: value, color: Theme.accent }]
    implicitHeight: 10
    implicitWidth: 200
    radius: height / 2
    color: Theme.field
    clip: true
    Row {
        anchors.fill: parent
        spacing: 2
        Repeater {
            model: root.parts
            Rectangle {
                required property var modelData
                height: root.height
                radius: root.radius
                width: modelData.share > 0 ? Math.max(4, modelData.share * (root.width - 2 * (root.parts.length - 1))) : 0
                visible: width > 0
                color: modelData.color
                Behavior on width { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }
            }
        }
    }
}
