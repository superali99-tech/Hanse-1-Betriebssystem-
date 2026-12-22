// A wide, rounded button with text.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

NovaButton {
    id: link

    implicitWidth: label.implicitWidth + 36
    implicitHeight: 38
    background: Glass {
        radius: height / 2
        on: link.on
        hovered: link.hovered
        pressed: link.pressed
        focused: link.visualFocus
    }
    contentItem: PlasmaComponents.Label {
        id: label
        text: link.text
        color: link.on ? "white" : Kirigami.Theme.textColor
        font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
}
