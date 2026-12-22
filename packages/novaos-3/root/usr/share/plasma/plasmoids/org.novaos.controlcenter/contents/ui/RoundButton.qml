// A round button with an icon.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

NovaButton {
    id: button

    property string iconName
    property int iconSize: 18
    property bool flat: false
    property color ink: on ? "white" : Kirigami.Theme.textColor

    implicitWidth: 38
    implicitHeight: 38
    background: Glass {
        radius: width / 2
        on: button.on
        hovered: button.hovered
        pressed: button.pressed
        focused: button.visualFocus
        visible: !button.flat || button.on || button.hovered || button.visualFocus
    }
    contentItem: Item {
        Kirigami.Icon {
            anchors.centerIn: parent
            width: button.iconSize
            height: button.iconSize
            source: button.iconName
            isMask: true
            color: button.ink
        }
    }
    PlasmaComponents.ToolTip {
        text: button.text
        visible: button.hovered && button.text !== ""
        delay: 600
    }
}
