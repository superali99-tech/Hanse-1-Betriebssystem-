// What is playing: cover, title and the three buttons.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

Item {
    id: card

    required property var cc
    readonly property var media: cc.media

    implicitHeight: 68
    Glass {
        anchors.fill: parent
        radius: 22
        hovered: mouse.containsMouse
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        onClicked: {
            card.media.raise();
            card.cc.close();
        }
    }
    RowLayout {
        anchors.fill: parent
        anchors.margins: 10
        anchors.rightMargin: 8
        spacing: 10
        Kirigami.ShadowedImage {
            implicitWidth: 48
            implicitHeight: 48
            radius: 13
            color: Qt.alpha(Kirigami.Theme.textColor, 0.1)
            source: card.media ? card.media.cover : ""
            fillMode: Image.PreserveAspectCrop
            sourceSize: Qt.size(96, 96)
            Kirigami.Icon {
                anchors.centerIn: parent
                width: 26
                height: 26
                visible: parent.status !== Image.Ready
                source: card.media && card.media.appIcon ? card.media.appIcon : "media-playback-playing-symbolic"
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: card.media ? card.media.title : ""
                elide: Text.ElideRight
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: card.media ? card.media.artist : ""
                visible: text !== ""
                opacity: 0.7
                elide: Text.ElideRight
                font: Kirigami.Theme.smallFont
                textFormat: Text.PlainText
            }
        }
        RoundButton {
            flat: true
            iconName: "media-skip-backward-symbolic"
            text: card.cc.tr("Zurück", "Previous")
            enabled: card.media && card.media.canPrevious
            onClicked: card.media.previous()
        }
        RoundButton {
            on: true
            iconName: card.media && card.media.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
            text: card.media && card.media.playing ? card.cc.tr("Pause", "Pause") : card.cc.tr("Abspielen", "Play")
            onClicked: card.media.playPause()
        }
        RoundButton {
            flat: true
            iconName: "media-skip-forward-symbolic"
            text: card.cc.tr("Weiter", "Next")
            enabled: card.media && card.media.canNext
            onClicked: card.media.next()
        }
    }
}
