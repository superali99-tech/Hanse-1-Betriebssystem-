// Frame of the pages: back button, title, switch, content, a link at the bottom.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

FocusScope {
    id: page

    required property var cc
    property string title
    property bool hasSwitch: false
    property bool switchOn: false
    property string message          // instead of the list
    property string linkText
    default property alias content: body.data
    signal back
    signal switched(bool on)
    signal linkClicked

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            RoundButton {
                iconName: "go-previous-symbolic"
                iconSize: 16
                text: page.cc.tr("Zurück", "Back")
                focus: true
                onClicked: page.back()
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: page.title
                font.pixelSize: 20
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
            }
            NovaSwitch {
                visible: page.hasSwitch
                checked: page.switchOn
                Accessible.name: page.title
                onToggled: {
                    page.switched(checked);
                    checked = Qt.binding(() => page.switchOn);
                }
            }
        }
        Item {
            id: body
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            PlasmaComponents.Label {
                anchors.centerIn: parent
                width: parent.width - 40
                visible: page.message !== ""
                text: page.message
                opacity: 0.75
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                textFormat: Text.PlainText
            }
        }
        RoundLink {
            Layout.fillWidth: true
            visible: page.linkText !== ""
            text: page.linkText
            onClicked: page.linkClicked()
        }
    }
}
