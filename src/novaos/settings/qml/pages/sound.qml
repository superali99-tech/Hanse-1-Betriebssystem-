import QtQuick
import QtQuick.Layouts
import Nova

Page {
    title: qsTr("Sound")
    parentTitle: qsTr("System")
    Component.onCompleted: Sound.refresh()
    Timer { interval: 1500; running: true; repeat: true; onTriggered: Sound.refresh() }

    Card {
        title: qsTr("Output")
        Entry {
            icon: Sound.data.mute || Sound.data.volume === 0 ? "audio-volume-muted-symbolic" : Sound.data.volume < 50 ? "audio-volume-medium-symbolic" : "audio-volume-high-symbolic"
            title: qsTr("Volume")
            off: Sound.data.outputs.length === 0
            Slide { unit: " %"; at: Sound.data.volume; name: qsTr("Volume"); implicitWidth: 280; onMoved2: v => { if (Sound.data.mute) Sound.setMute(false); Sound.setVolume(v) } }
            Round { glyph: Sound.data.mute ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"; on: Sound.data.mute; tip: Sound.data.mute ? qsTr("Sound on") : qsTr("Sound off"); onClicked: Sound.setMute(!Sound.data.mute) }
        }
        Entry {
            title: qsTr("Play sound on")
            hint: Sound.data.outputs.length ? "" : qsTr("No loudspeaker found")
            Pick { visible: Sound.data.outputs.length > 0; name: qsTr("Play sound on"); implicitWidth: 320; choices: Sound.data.outputs; at: Sound.data.output; onPicked: v => Sound.setOutput(v) }
        }
        Entry {
            title: qsTr("Test")
            hint: qsTr("A voice says “left” and “right”")
            off: Sound.data.outputs.length === 0
            Push { text: qsTr("Play"); glyph: "media-playback-start-symbolic"; onClicked: Sound.test() }
        }
    }
    Card {
        title: qsTr("Microphone")
        Entry {
            icon: Sound.data.micMute ? "microphone-sensitivity-muted-symbolic" : "audio-input-microphone-symbolic"
            title: qsTr("Sensitivity")
            off: Sound.data.inputs.length === 0
            Slide { unit: " %"; at: Sound.data.micVolume; name: qsTr("Sensitivity"); implicitWidth: 280; onMoved2: v => Sound.setMicVolume(v) }
            Round { glyph: Sound.data.micMute ? "microphone-sensitivity-muted-symbolic" : "audio-input-microphone-symbolic"; on: Sound.data.micMute; tip: Sound.data.micMute ? qsTr("Microphone on") : qsTr("Microphone off"); onClicked: Sound.setMicMute(!Sound.data.micMute) }
        }
        Entry {
            title: qsTr("Record with")
            hint: Sound.data.inputs.length ? "" : qsTr("No microphone found")
            Pick { visible: Sound.data.inputs.length > 0; name: qsTr("Record with"); implicitWidth: 320; choices: Sound.data.inputs; at: Sound.data.input; onPicked: v => Sound.setInput(v) }
        }
    }
    Card {
        title: qsTr("Volume of each app")
        Entry { visible: Sound.data.apps.length === 0; title: qsTr("No app is playing sound right now"); hint: qsTr("As soon as an app plays something, it appears here.") }
        Repeater {
            model: Sound.data.apps.length
            Entry {
                readonly property var one: Sound.data.apps[index] ?? ({ name: "", icon: "", volume: 0, mute: false, id: 0 })
                leading: Glyph { name: one.icon + ",audio-card"; size: 26 }
                title: one.name
                Slide { unit: " %"; at: one.volume; name: one.name; implicitWidth: 240; onMoved2: v => Sound.setAppVolume(one.id, v) }
                Round { glyph: one.mute ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"; on: one.mute; tip: one.mute ? qsTr("Sound on") : qsTr("Sound off"); onClicked: Sound.setAppMute(one.id, !one.mute) }
            }
        }
    }
    Card {
        Entry { icon: "configure"; title: qsTr("More sound settings"); hint: qsTr("Balance, profiles of the sound card, signal sounds"); link: true; onClicked: System.open("systemsettings", ["kcm_pulseaudio"]) }
    }
}
