// Login splash of NovaOS 3 "Supernova": goes on where the boot screen and the login screen stop -
// the same background, the logo with its ring of lights, which shows how far the desktop is.
// Plain QtQuick only, so that it works with every graphics driver. (build.sh puts it into the
// global themes NovaOS and NovaOS Dark.)
import QtQuick

Rectangle {
    id: root

    property int stage   // 0-6, set by KSplash
    readonly property real unit: Math.max(1, height / 1080)
    readonly property int lights: 48
    property real progress: Math.min(1, stage / 6)
    property real comet: 0

    color: "#0b0a22"
    Behavior on progress { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
    NumberAnimation on comet { from: 0; to: 1; duration: 2200; loops: Animation.Infinite }

    Image {
        anchors.fill: parent
        source: "file:///usr/share/novaos/artwork/login-background-3.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
    }

    Item {
        id: centre
        anchors.centerIn: parent
        width: 280 * root.unit
        height: width
        opacity: 0
        scale: 0.9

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
                x: centre.width / 2 + Math.sin(angle) * 124 * root.unit - width / 2
                y: centre.height / 2 - Math.cos(angle) * 124 * root.unit - height / 2
                color: Qt.tint("#a78bfa", Qt.rgba(0.40, 0.90, 0.98, Math.abs(index * 2 / root.lights - 1)))
                opacity: Math.min(1, (on ? 0.85 : 0.22) + 0.8 * tail)
                Behavior on opacity { NumberAnimation { duration: 120 } }
            }
        }
        Image {
            anchors.centerIn: parent
            source: "images/logo.svg"
            sourceSize.width: 132 * root.unit
            sourceSize.height: 132 * root.unit
        }
    }
    Text {
        id: hello
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: centre.bottom
        anchors.topMargin: 26 * root.unit
        text: Qt.locale().name.startsWith("de") ? "Willkommen" : "Welcome"
        color: "white"
        font.family: "Inter"
        font.pixelSize: 30 * root.unit
        font.weight: Font.DemiBold
        opacity: centre.opacity
    }

    ParallelAnimation {
        running: true
        NumberAnimation { target: centre; property: "opacity"; to: 1; duration: 350; easing.type: Easing.OutCubic }
        NumberAnimation { target: centre; property: "scale"; to: 1; duration: 450; easing.type: Easing.OutBack }
    }
}
