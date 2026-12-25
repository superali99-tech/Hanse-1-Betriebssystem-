// A slider. While it is held it does not jump back to what the system says ("at").
import QtQuick
import QtQuick.Templates as T

T.Slider {
    id: root
    property real at: 0
    property string unit
    property bool showValue: true
    property string name
    signal moved2(real value)
    implicitWidth: 220
    implicitHeight: 32
    from: 0
    to: 100
    stepSize: 1
    snapMode: T.Slider.SnapAlways
    hoverEnabled: true
    rightPadding: showValue ? 48 : 0
    Accessible.name: name
    Binding on value { value: root.at; when: !root.pressed && !hold.running; restoreMode: Binding.RestoreNone }
    Timer { id: hold; interval: 1200 }          // until the system has taken it over
    onMoved: { hold.restart(); moved2(value) }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    WheelHandler { onWheel: event => { root.value = Math.max(root.from, Math.min(root.to, root.value + (event.angleDelta.y > 0 ? 1 : -1) * Math.max(root.stepSize, (root.to - root.from) / 50))); hold.restart(); root.moved2(root.value) } }
    background: Rectangle {
        x: root.leftPadding
        y: (root.height - height) / 2
        width: root.availableWidth
        height: 5
        radius: 2.5
        color: Theme.field
        border.width: 1
        border.color: Theme.line
        opacity: root.enabled ? 1 : 0.5
        Rectangle { width: Math.max(5, root.visualPosition * parent.width); height: parent.height; radius: 2.5; color: Theme.accent }
    }
    handle: Rectangle {
        x: root.leftPadding + root.visualPosition * (root.availableWidth - width)
        y: (root.height - height) / 2
        width: 20
        height: 20
        radius: 10
        color: "#ffffff"
        border.width: 1
        border.color: Qt.rgba(0, 0, 0, 0.18)
        scale: root.pressed ? 0.95 : 1
        Rectangle {
            anchors.centerIn: parent
            width: root.pressed ? 9 : root.hovered || root.visualFocus ? 13 : 11
            height: width
            radius: width / 2
            color: Theme.accent
            Behavior on width { NumberAnimation { duration: 90 } }
        }
    }
    Text {
        visible: root.showValue
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        text: Math.round(root.value) + root.unit
        color: Theme.muted
        font.pixelSize: 13
    }
}
