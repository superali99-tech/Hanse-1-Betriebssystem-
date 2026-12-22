// Base of everything that can be clicked: mouse, touch, keyboard and screen readers.
import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    property bool on: false

    hoverEnabled: true
    focusPolicy: Qt.TabFocus   // a mouse click does not leave a focus ring behind
    opacity: enabled ? 1 : 0.4
    Accessible.name: text
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
}
