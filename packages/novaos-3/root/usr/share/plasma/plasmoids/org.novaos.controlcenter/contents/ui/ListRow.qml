// One line of a page: icon, name, second line, sign on the right.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

NovaButton {
    id: row

    property string iconName
    property string subtitle
    property string sign            // small icon on the right
    property bool busy: false

    implicitHeight: 52
    leftPadding: 10
    rightPadding: 14
    Accessible.description: subtitle

    background: Glass {
        radius: 18
        hovered: row.hovered
        pressed: row.pressed
        focused: row.visualFocus
        visible: row.on || row.hovered || row.visualFocus
    }
    contentItem: RowLayout {
        spacing: 12
        Rectangle {
            implicitWidth: 34
            implicitHeight: 34
            radius: 17
            color: row.on ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.08)
            Kirigami.Icon {
                anchors.centerIn: parent
                width: 18
                height: 18
                source: row.iconName
                isMask: true
                color: row.on ? "white" : Kirigami.Theme.textColor
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: row.text
                elide: Text.ElideRight
                font.weight: row.on ? Font.DemiBold : Font.Normal
                textFormat: Text.PlainText
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: row.subtitle
                visible: text !== ""
                opacity: 0.7
                elide: Text.ElideRight
                font: Kirigami.Theme.smallFont
                textFormat: Text.PlainText
            }
        }
        PlasmaComponents.BusyIndicator {
            implicitWidth: 22
            implicitHeight: 22
            running: row.busy
            visible: running
        }
        Kirigami.Icon {
            implicitWidth: 16
            implicitHeight: 16
            visible: row.sign !== "" && !row.busy
            source: row.sign
            isMask: true
            color: Kirigami.Theme.textColor
            opacity: 0.6
        }
    }
}
