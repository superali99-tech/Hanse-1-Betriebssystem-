// Light or dark as a small desktop.
import QtQuick
import Nova

Rectangle {
    id: root
    property bool dark: true
    property string text
    readonly property bool on: Look.data.dark === dark
    implicitWidth: 250
    implicitHeight: 172
    radius: 14
    color: Theme.card
    border.width: on ? 2 : 1
    border.color: on || activeFocus ? Theme.accent : Theme.line
    activeFocusOnTab: true
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
    Accessible.checked: on
    Keys.onSpacePressed: Look.setDark(dark)

    Picture {
        x: 8
        y: 8
        width: parent.width - 16
        height: 122
        radius: 8
        path: "/usr/share/wallpapers/NovaQuasar/contents/" + (root.dark ? "images_dark" : "images") + "/3840x2160.jpg"
        Rectangle {
            x: parent.width * 0.2
            y: 18
            width: parent.width * 0.6
            height: 68
            radius: 6
            color: root.dark ? "#1c1e24" : "#ffffff"
            Column {
                x: 10
                y: 11
                spacing: 6
                Rectangle { width: 58; height: 7; radius: 3; color: root.dark ? "#f3f4f8" : "#1b1e25" }
                Rectangle { width: 88; height: 5; radius: 2; color: root.dark ? "#555b69" : "#c6ccd8" }
                Rectangle { width: 36; height: 12; radius: 4; color: Look.data.accent }
            }
        }
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: 14
            color: root.dark ? "#e616181d" : "#e6f3f5f9"
            Row { anchors.centerIn: parent; spacing: 5; Repeater { model: 5; Rectangle { width: 7; height: 7; radius: 2; color: index === 0 ? Look.data.accent : root.dark ? "#555b69" : "#b2bac9" } } }
        }
    }
    Label { x: 14; y: 140; text: root.text; strong: true }
    Rectangle { visible: root.on; x: parent.width - 32; y: 140; width: 20; height: 20; radius: 10; color: Theme.accent; Glyph { anchors.centerIn: parent; name: "checkmark-symbolic,dialog-ok-apply-symbolic"; size: 14; color: Theme.onAccent } }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (!root.on) Look.setDark(root.dark) }
}
