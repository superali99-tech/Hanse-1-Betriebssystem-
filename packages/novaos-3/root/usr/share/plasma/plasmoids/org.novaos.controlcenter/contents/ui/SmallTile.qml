// A small tile: icon above a short name.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

NovaButton {
    id: tile

    property string iconName
    readonly property color ink: on ? "white" : Kirigami.Theme.textColor

    implicitHeight: 66
    Layout.fillWidth: true
    Layout.preferredWidth: 80   // all the same width
    padding: 4
    Accessible.checkable: true
    Accessible.checked: on

    background: Glass {
        radius: 20
        on: tile.on
        hovered: tile.hovered
        pressed: tile.pressed
        focused: tile.visualFocus
    }
    contentItem: Item {
        Column {
            anchors.centerIn: parent
            width: parent.width
            spacing: 5
            Kirigami.Icon {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 20
                height: 20
                source: tile.iconName
                isMask: true
                color: tile.ink
            }
            PlasmaComponents.Label {
                width: parent.width
                text: tile.text
                color: tile.ink
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                font: Kirigami.Theme.smallFont
                textFormat: Text.PlainText
            }
        }
    }
}
