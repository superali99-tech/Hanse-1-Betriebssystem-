// The surface of tiles and buttons: faint glass, or the accent colour when something is on.
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: glass

    property bool on: false
    property bool hovered: false
    property bool pressed: false
    property bool focused: false
    readonly property color accent: Kirigami.Theme.highlightColor

    radius: 20
    color: Qt.alpha(Kirigami.Theme.textColor, pressed ? 0.17 : hovered ? 0.12 : 0.07)
    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

    Rectangle {
        anchors.fill: parent
        radius: parent.radius
        opacity: glass.on ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.lighter(glass.accent, glass.pressed ? 0.94 : glass.hovered ? 1.08 : 1) }
            GradientStop { position: 1; color: Qt.lighter(Kirigami.ColorUtils.linearInterpolation(glass.accent, "#1fa2ff", 0.5), glass.pressed ? 0.94 : glass.hovered ? 1.08 : 1) }
        }
    }
    Rectangle {   // keyboard focus
        anchors.fill: parent
        anchors.margins: -3
        radius: parent.radius + 3
        color: "transparent"
        border.width: 2
        border.color: glass.accent
        visible: glass.focused
    }
}
