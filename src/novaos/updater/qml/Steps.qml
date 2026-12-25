// Where an update is: three steps, "at" = how many of them are done (1.5 = the second one is half done).
import QtQuick

Row {
    id: root
    property var names: []
    property real at: 0
    spacing: 8
    height: 28
    Repeater {
        model: root.names
        Item {
            id: step
            required property string modelData
            required property int index
            readonly property real share: Math.max(0, Math.min(1, root.at - index))
            width: (root.width - root.spacing * (root.names.length - 1)) / root.names.length
            height: 28
            Rectangle {
                width: parent.width
                height: 5
                radius: 2.5
                color: Qt.rgba(1, 1, 1, 0.2)
                Rectangle {
                    width: parent.width * step.share
                    height: 5
                    radius: 2.5
                    color: "#8dbdff"
                    Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                }
            }
            Text {
                y: 11
                width: parent.width
                elide: Text.ElideRight
                text: step.modelData
                color: Qt.rgba(1, 1, 1, step.share > 0 || step.index === Math.floor(root.at) ? 0.95 : 0.55)
                font.pixelSize: 12
                font.weight: step.index === Math.floor(root.at) ? Font.DemiBold : Font.Normal
            }
        }
    }
}
