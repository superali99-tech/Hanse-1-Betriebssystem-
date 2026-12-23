// Login splash of NovaOS 3 "Supernova": goes on where the login screen stops. The same picture, and
// the logo becomes the core of the supernova; its ring of lights shows how far the desktop is.
// Plain QtQuick only, so that it works with every graphics driver. (build.sh puts it into the
// global themes NovaOS and NovaOS Dark.)
import QtQuick

Rectangle {
    id: root

    property int stage   // 0-6, set by KSplash
    readonly property real unit: Math.min(width / 1600, height / 1000)
    readonly property real starY: 0.44   // STAR in artwork/generate_nova3.py
    readonly property int lights: 48
    property real progress: Math.min(1, stage / 6)
    property real comet: 0

    color: "#0a0920"
    Behavior on progress { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
    NumberAnimation on comet { from: 0; to: 1; duration: 2200; loops: Animation.Infinite }

    Image {
        id: sky
        anchors.fill: parent
        source: "file:///usr/share/novaos/artwork/login-background-3.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        opacity: 0.62   // as dark as behind the login screen
        transformOrigin: Item.Center
        NumberAnimation on scale { from: 1.10; to: 1; duration: 1600; easing.type: Easing.OutCubic }
    }

    Item {
        id: core
        x: (root.width - width) / 2
        y: root.height / 2 + (root.starY - 0.5) * Math.max(root.height, root.width * 9 / 16) - height / 2
        width: 280 * root.unit
        height: width
        opacity: 0
        scale: 0.86

        Repeater {
            model: root.lights
            Rectangle {
                required property int index
                readonly property real angle: 2 * Math.PI * index / root.lights
                readonly property real tail: Math.max(0, 1 - 6 * ((root.comet - index / root.lights + 1) % 1))
                readonly property bool on: index < root.progress * root.lights
                width: 6 * root.unit
                height: width
                radius: width / 2
                antialiasing: true
                x: core.width / 2 + Math.sin(angle) * 122 * root.unit - width / 2
                y: core.height / 2 - Math.cos(angle) * 122 * root.unit - height / 2
                color: "white"
                opacity: Math.min(1, (on ? 0.85 : 0.26) + 0.8 * tail)
                Behavior on opacity { NumberAnimation { duration: 120 } }
            }
        }
        Image {
            anchors.centerIn: parent
            source: "images/logo.svg"
            sourceSize.width: 136 * root.unit
            sourceSize.height: 136 * root.unit
        }
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: core.bottom
        anchors.topMargin: 34 * root.unit
        text: Qt.locale().name.startsWith("de") ? "Willkommen" : "Welcome"
        color: "white"
        font.family: "Inter"
        font.pixelSize: 34 * root.unit
        font.weight: Font.DemiBold
        opacity: core.opacity
    }

    ParallelAnimation {
        running: true
        NumberAnimation { target: core; property: "opacity"; to: 1; duration: 350; easing.type: Easing.OutCubic }
        NumberAnimation { target: core; property: "scale"; to: 1; duration: 600; easing.type: Easing.OutBack }
    }
}
