// Start screen of NovaOS 4 after the login: the star of the logo, around it a tilted orbit of light. A comet
// runs on it, and the orbit fills up while the desktop is loading. Plain QtQuick only: works with every driver.
import QtQuick

Rectangle {
    id: root

    property int stage   // 0-6, set by KSplash
    readonly property real unit: Math.min(width / 1600, height / 900)
    readonly property int lights: 90
    property real progress: Math.min(1, (stage + 0.6) / 6)
    property real comet: 0

    color: "#05060c"
    Behavior on progress { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }
    NumberAnimation on comet { from: 0; to: 1; duration: 1900; loops: Animation.Infinite }

    Image {
        anchors.fill: parent
        source: "file:///usr/share/novaos/artwork/login-background-4.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        opacity: 0.30
        NumberAnimation on scale { from: 1.08; to: 1; duration: 1800; easing.type: Easing.OutCubic }
    }

    Item {
        id: core
        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: -46 * root.unit }
        width: 300 * root.unit
        height: width
        opacity: 0
        scale: 0.86

        Image {
            anchors.centerIn: parent
            width: 150 * root.unit
            height: width
            source: "images/star.svg"
            sourceSize: Qt.size(width, height)
        }
        Repeater {   // the orbit: dots at the back are small and behind the star, those in front are large
            model: root.lights
            Rectangle {
                required property int index
                readonly property real part: index / root.lights
                readonly property real angle: 2 * Math.PI * part - Math.PI
                readonly property real u: Math.cos(angle) * 138 * root.unit
                readonly property real v: Math.sin(angle) * 44 * root.unit
                readonly property real near: 0.5 + 0.5 * Math.sin(angle)
                readonly property real tail: Math.max(0, 1 - 4.5 * ((root.comet - part + 1) % 1))
                readonly property real hue: 0.5 + 0.5 * Math.cos(angle)
                width: (4.2 + 3.6 * near) * root.unit
                height: width
                radius: width / 2
                antialiasing: true
                z: near > 0.5 ? 1 : -1
                x: core.width / 2 + u * 0.914 + v * 0.407 - width / 2
                y: core.height / 2 - u * 0.407 + v * 0.914 - height / 2
                color: hue < 0.33 ? Qt.tint("#ffb45e", Qt.rgba(1, 0.36, 0.49, hue * 3))
                     : hue < 0.66 ? Qt.tint("#ff5d7e", Qt.rgba(0.64, 0.30, 0.94, (hue - 0.33) * 3)) : Qt.tint("#a44cf0", Qt.rgba(0.25, 0.48, 1, (hue - 0.66) * 3))
                opacity: Math.min(1, (part < root.progress ? 0.80 : 0.16) + tail)
                Behavior on opacity { NumberAnimation { duration: 90 } }
            }
        }
    }
    Text {
        anchors { horizontalCenter: parent.horizontalCenter; top: core.bottom; topMargin: 26 * root.unit }
        text: Qt.locale().name.startsWith("de") ? "Willkommen" : "Welcome"
        color: "white"
        font { family: "Inter"; pixelSize: 33 * root.unit; weight: Font.DemiBold; letterSpacing: 0.4 }
        opacity: core.opacity
    }

    ParallelAnimation {
        running: true
        NumberAnimation { target: core; property: "opacity"; to: 1; duration: 350; easing.type: Easing.OutCubic }
        NumberAnimation { target: core; property: "scale"; to: 1; duration: 700; easing.type: Easing.OutBack }
    }
}
