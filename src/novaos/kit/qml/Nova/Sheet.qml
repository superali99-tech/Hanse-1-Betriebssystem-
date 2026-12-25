// A question or a small form in front of the page; the rest goes dark. Escape closes it.
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

T.Popup {
    id: root
    property string title
    property string text
    property string icon
    property color tint: Theme.accent
    property alias buttons: foot.data
    default property alias content: middle.data
    parent: T.Overlay.overlay
    x: Math.round((parent.width - width) / 2)
    y: Math.round((parent.height - height) / 2)
    width: Math.min(440, parent.width - 40)
    height: Math.min(implicitHeight, parent.height - 40)
    implicitHeight: body.implicitHeight + 48
    padding: 24
    modal: true
    focus: true
    dim: true
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside
    T.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.5); Behavior on opacity { NumberAnimation { duration: 130 } } }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 130 }
        NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 150; easing.type: Easing.OutCubic }
    }
    exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 90 } }
    background: Rectangle { radius: 18; color: Theme.card; border.width: 1; border.color: Theme.line }
    contentItem: ColumnLayout {
        id: body
        spacing: 14
        RowLayout {
            spacing: 14
            visible: root.title !== ""
            Tile { visible: root.icon !== ""; name: root.icon; tint: root.tint; size: 40 }
            Label { text: root.title; font.pixelSize: 19; font.weight: Font.Bold; Layout.fillWidth: true }
        }
        Label { text: root.text; muted: true; visible: text !== ""; Layout.fillWidth: true }
        ColumnLayout { id: middle; spacing: 10; Layout.fillWidth: true; visible: children.length > 0 }
        RowLayout {
            id: foot
            Layout.alignment: Qt.AlignRight
            Layout.topMargin: 6
            spacing: 10
            visible: children.length > 0
        }
    }
}
