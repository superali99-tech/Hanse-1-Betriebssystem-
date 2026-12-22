// Where the sound comes out, the microphone and the volume of every app.
import QtQuick
import QtQuick.Layouts
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

ListPage {
    id: page

    readonly property var audio: cc.audio
    title: cc.tr("Ton", "Sound")
    linkText: cc.tr("Ton-Einstellungen", "Sound settings")
    onLinkClicked: {
        cc.close();
        KCMUtils.KCMLauncher.openSystemSettings("kcm_pulseaudio");
    }

    PlasmaComponents.ScrollView {
        id: scroll
        anchors.fill: parent
        contentWidth: availableWidth

        ColumnLayout {
            width: scroll.availableWidth
            spacing: 4

            Title { text: page.cc.tr("Ausgabe", "Output") }
            Repeater {
                model: page.audio.outputs
                ListRow {
                    required property var model
                    Layout.fillWidth: true
                    iconName: /head(set|phone)/i.test(model.IconName + model.Description) ? "audio-headphones-symbolic" : /hdmi|displayport/i.test(model.Name + model.Description) ? "video-display-symbolic" : "audio-speakers-symbolic"
                    text: page.audio.nameOf(model.PulseObject)
                    subtitle: on ? page.cc.tr("Wird benutzt", "In use") : ""
                    on: model.PulseObject.default
                    onClicked: model.PulseObject.default = true
                }
            }
            Title {
                visible: inputs.count > 0
                text: page.cc.tr("Mikrofon", "Microphone")
            }
            Repeater {
                id: inputs
                model: page.audio.inputs
                BigSlider {
                    required property var model
                    Layout.fillWidth: true
                    iconName: model.Muted ? "microphone-sensitivity-muted-symbolic" : "audio-input-microphone-symbolic"
                    label: page.audio.nameOf(model.PulseObject)
                    current: Math.min(100, page.audio.toPercent(model.Volume))
                    dimmed: model.Muted
                    iconButton: true
                    iconText: label
                    onIconClicked: model.Muted = !model.Muted
                    onChanged: to => page.audio.setVolume(model.PulseObject, to)
                }
            }
            Title {
                visible: apps.count > 0
                text: page.cc.tr("Apps", "Apps")
            }
            Repeater {
                id: apps
                model: page.audio.apps
                RowLayout {
                    id: app
                    required property var model
                    readonly property string name: model.Client && model.Client.name ? model.Client.name : model.Name
                    Layout.fillWidth: true
                    spacing: 8
                    Kirigami.Icon {
                        implicitWidth: 28
                        implicitHeight: 28
                        source: app.model.IconName || "audio-volume-high"
                        PlasmaComponents.ToolTip.text: app.name
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        PlasmaComponents.Label {
                            Layout.fillWidth: true
                            text: app.name
                            elide: Text.ElideRight
                            font: Kirigami.Theme.smallFont
                            textFormat: Text.PlainText
                        }
                        BigSlider {
                            Layout.fillWidth: true
                            implicitHeight: 38
                            iconName: page.audio.iconFor(current, dimmed)
                            label: app.name
                            current: Math.min(100, page.audio.toPercent(app.model.Volume))
                            dimmed: app.model.Muted
                            iconButton: true
                            onIconClicked: app.model.Muted = !app.model.Muted
                            onChanged: to => page.audio.setVolume(app.model.PulseObject, to)
                        }
                    }
                }
            }
        }
    }

    component Title: PlasmaComponents.Label {
        Layout.fillWidth: true
        Layout.topMargin: 6
        Layout.leftMargin: 6
        opacity: 0.7
        font.weight: Font.DemiBold
        textFormat: Text.PlainText
    }
}
