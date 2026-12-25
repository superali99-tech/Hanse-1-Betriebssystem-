// The sign of Neo. While Neo works it turns and breathes; "aura" is the light behind it on the start page.
import QtQuick
import Nova

Item {
    id: root
    property int size: 28
    property bool busy: false
    property bool aura: false
    implicitWidth: size
    implicitHeight: size

    Image {
        visible: root.aura
        anchors.centerIn: parent
        source: "glow.svg"
        width: root.size * 4.6
        height: width
        sourceSize: Qt.size(400, 400)
        opacity: Theme.dark ? 0.9 : 0.55
        RotationAnimator on rotation { running: root.aura && root.visible; from: 0; to: 360; duration: 40000; loops: Animation.Infinite }
    }
    Glyph {
        id: star
        anchors.centerIn: parent
        name: "nova-neo"
        size: root.size
        RotationAnimator on rotation { running: root.busy; from: 0; to: 360; duration: 2600; loops: Animation.Infinite; onRunningChanged: if (!running) star.rotation = 0 }
        SequentialAnimation on scale {
            running: root.busy
            loops: Animation.Infinite
            NumberAnimation { to: 0.82; duration: 650; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.0; duration: 650; easing.type: Easing.InOutSine }
            onRunningChanged: if (!running) star.scale = 1
        }
    }
}
