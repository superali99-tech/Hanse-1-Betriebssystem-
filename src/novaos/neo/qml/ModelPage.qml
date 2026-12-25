// The models: what they are good at, what is behind them, loading and deleting.
import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    widest: 760
    title: qsTr("What Neo thinks with")
    hint: qsTr("Load a model once and Neo works without internet. Your questions never leave this PC.")
    parentTitle: qsTr("Back")
    property string gone

    Repeater {
        model: Models.data.models
        delegate: Rectangle {
            id: card
            required property var modelData
            readonly property bool here: Talk.model === modelData.id
            readonly property bool loads: (Models.job.id ?? "") === modelData.id
            Layout.fillWidth: true
            implicitHeight: inside.implicitHeight + 34
            radius: 18
            color: Theme.card
            border.width: here ? 2 : 1
            border.color: here ? Theme.accent : Theme.line
            ColumnLayout {
                id: inside
                x: 20; y: 17
                width: parent.width - 40
                spacing: 12
                RowLayout {
                    spacing: 14
                    Star { size: 38; busy: card.loads; opacity: card.modelData.there || card.loads ? 1 : 0.55; Layout.alignment: Qt.AlignTop }
                    ColumnLayout {
                        spacing: 3
                        Layout.fillWidth: true
                        RowLayout {
                            spacing: 9
                            Label { text: card.modelData.name; font.pixelSize: 17; font.weight: Font.Bold }
                            Rectangle {
                                visible: card.modelData.advised
                                implicitWidth: tag.implicitWidth + 16; implicitHeight: 21; radius: 7; color: Theme.accentSoft
                                Label { id: tag; anchors.centerIn: parent; text: qsTr("Recommended for this PC"); font.pixelSize: 11; font.weight: Font.DemiBold; color: Theme.accentText }
                            }
                        }
                        Label { text: card.modelData.text; Layout.fillWidth: true }
                        Label {
                            Layout.fillWidth: true
                            muted: true
                            font.pixelSize: 12
                            textFormat: Text.StyledText
                            text: qsTr("Behind it: %1").arg('<a href="' + card.modelData.page + '">' + card.modelData.behind + '</a>') + " · " + card.modelData.licence + " · " + card.modelData.size
                            onLinkActivated: link => Qt.openUrlExternally(link)
                            HoverHandler { cursorShape: parent.hoveredLink !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor }
                        }
                        Label { visible: card.modelData.heavy; text: qsTr("This PC has little memory for it. It can be slow or not start."); color: Theme.warn; font.pixelSize: 12; Layout.fillWidth: true }
                    }
                    RowLayout {
                        spacing: 6
                        Layout.alignment: Qt.AlignVCenter
                        Round { visible: card.modelData.there || (card.modelData.half > 0 && !card.loads); glyph: "edit-delete-symbolic"; tip: qsTr("Delete from this PC"); onClicked: { sheet.id = card.modelData.id; sheet.text = qsTr("%1 frees %2. You can load it again at any time.").arg(card.modelData.name).arg(card.modelData.size); sheet.open() } }
                        Push { visible: card.modelData.there && !card.here; text: qsTr("Use"); onClicked: Talk.setModel(card.modelData.id) }
                        Label { visible: card.modelData.there && card.here; text: qsTr("In use"); color: Theme.accentText; font.weight: Font.DemiBold }
                        Push { visible: !card.modelData.there && !card.loads; enabled: !Models.job.id; main: card.modelData.advised; glyph: "download-symbolic"; text: card.modelData.half > 0 ? qsTr("Go on (%1 %)").arg(card.modelData.half) : qsTr("Fetch"); onClicked: Models.load(card.modelData.id) }
                        Push { visible: card.loads; text: qsTr("Pause"); onClicked: Models.pause() }
                    }
                }
                ColumnLayout {
                    visible: card.loads
                    spacing: 6
                    Meter { Layout.fillWidth: true; value: (Models.job.percent ?? 0) / 100 }
                    Label { text: Models.job.text ?? ""; muted: true; font.pixelSize: 12 }
                }
            }
        }
    }
    Label {
        Layout.fillWidth: true
        muted: true
        font.pixelSize: 12
        text: qsTr("The models are open models of other makers and come from huggingface.co. Every AI makes mistakes, small ones more often: check what matters to you.")
    }
    Sheet {
        id: sheet
        property string id
        title: qsTr("Delete this model?")
        icon: "edit-delete-symbolic"
        tint: Theme.bad
        buttons: [Push { text: qsTr("Cancel"); onClicked: sheet.close() }, Push { text: qsTr("Delete"); bad: true; onClicked: { sheet.close(); Models.remove(sheet.id) } }]
    }
}
