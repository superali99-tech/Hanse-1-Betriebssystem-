// A large slider that is easy to hit: icon on the left, value on the right.
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

T.Slider {
    id: slider

    property string iconName
    property string label
    property real current: 0        // the real value; the slider follows it unless it is being moved
    property bool dimmed: false     // sound switched off
    property bool iconButton: false
    property string iconText
    property int wheelRest: 0
    signal iconClicked
    signal changed(real to)
    signal finished

    implicitWidth: 300
    implicitHeight: 46
    from: 0
    to: 100
    stepSize: 1
    Accessible.name: label

    onMoved: changed(value)
    onPressedChanged: if (!pressed) { finished(); }
    Binding {
        target: slider
        property: "value"
        value: slider.current
        when: !slider.pressed
        restoreMode: Binding.RestoreNone
    }
    Keys.onPressed: event => {
        const step = event.key === Qt.Key_Right || event.key === Qt.Key_Up ? 5 : event.key === Qt.Key_Left || event.key === Qt.Key_Down ? -5 : 0;
        if (step !== 0 && (event.key === Qt.Key_Left || event.key === Qt.Key_Right)) {
            slider.changed(Math.max(slider.from, Math.min(slider.to, slider.value + step)));
            event.accepted = true;
        }
    }

    background: Rectangle {
        radius: height / 2
        color: Qt.alpha(Kirigami.Theme.textColor, slider.hovered ? 0.12 : 0.08)

        Percent { color: Kirigami.Theme.textColor }
        Glass {
            id: fill
            width: slider.handle.x + slider.handle.width
            height: parent.height
            radius: parent.radius
            on: !slider.dimmed
            opacity: slider.dimmed ? 0.6 : 1
        }
        Item {   // the same number once more in white, only where the colour is
            width: fill.width
            height: parent.height
            clip: true
            visible: !slider.dimmed
            Percent { color: "white" }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: height / 2
            color: "transparent"
            border.width: 2
            border.color: Kirigami.Theme.highlightColor
            visible: slider.visualFocus
        }
    }
    handle: Item {
        x: slider.visualPosition * (slider.width - width)
        width: slider.height
        height: slider.height
    }
    Kirigami.Icon {
        anchors.verticalCenter: parent.verticalCenter
        x: Math.round((slider.height - width) / 2)
        width: 20
        height: 20
        source: slider.iconName
        isMask: true
        color: slider.dimmed ? Kirigami.Theme.textColor : "white"
    }
    MouseArea {
        id: iconMouse
        width: slider.height
        height: slider.height
        enabled: slider.iconButton
        visible: enabled
        hoverEnabled: true
        onClicked: slider.iconClicked()
        PlasmaComponents.ToolTip {
            text: slider.iconText
            visible: iconMouse.containsMouse && text !== ""
            delay: 600
        }
    }
    component Percent: PlasmaComponents.Label {
        x: slider.width - width - 16
        height: slider.height
        verticalAlignment: Text.AlignVCenter
        text: Math.round(slider.value) + " %"
        font.weight: Font.DemiBold
        textFormat: Text.PlainText
    }
    WheelHandler {
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: event => {
            slider.wheelRest += (event.inverted ? -1 : 1) * (event.angleDelta.y || -event.angleDelta.x);
            const steps = Math.trunc(slider.wheelRest / 120);
            slider.wheelRest -= steps * 120;
            if (steps !== 0) {
                slider.changed(Math.max(slider.from, Math.min(slider.to, slider.value + steps * 5)));
                slider.finished();
            }
        }
    }
}
