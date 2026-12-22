// The switch at the top of a page.
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.Switch {
    id: control

    implicitWidth: 50
    implicitHeight: 30
    hoverEnabled: true
    focusPolicy: Qt.TabFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    indicator: Glass {
        width: control.width
        height: control.height
        radius: height / 2
        on: control.checked
        hovered: control.hovered
        pressed: control.pressed
        focused: control.visualFocus
        Rectangle {
            width: 24
            height: 24
            radius: 12
            y: 3
            x: 3 + control.visualPosition * (parent.width - width - 6)
            color: control.checked ? "white" : Qt.alpha(Kirigami.Theme.textColor, 0.55)
            Behavior on x { NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutCubic } }
        }
    }
}
