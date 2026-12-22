// Sound: volume, output device, microphone and the apps that are playing (package plasma-pa).
import QtQuick
import org.kde.plasma.private.volume

Item {
    id: audio

    readonly property var sink: PreferredDevice.sink && PreferredDevice.sink.name !== "auto_null" ? PreferredDevice.sink : null
    readonly property bool available: sink !== null
    readonly property int percent: sink ? toPercent(sink.volume) : 0
    readonly property bool muted: !sink || sink.muted
    readonly property string iconName: iconFor(percent, muted)
    readonly property alias outputs: outputModel
    readonly property alias inputs: inputModel
    readonly property alias apps: appModel

    function toPercent(volume) {
        return Math.round(volume / PulseAudio.NormalVolume * 100);
    }
    function iconFor(p, off) {
        return "audio-volume-" + (off || p <= 0 ? "muted" : p <= 33 ? "low" : p <= 66 ? "medium" : "high") + "-symbolic";
    }
    // object: an output, a microphone or an app
    function setVolume(object, p) {
        if (object) {
            object.volume = Math.round(Math.max(0, Math.min(100, p)) * PulseAudio.NormalVolume / 100);
            object.muted = p <= 0;
        }
    }
    function change(delta) {
        setVolume(sink, percent + delta);
        beep();
    }
    function toggleMute() {
        if (sink) {
            sink.muted = !sink.muted;
        }
    }
    function beep() {   // the same short sound as Plasma, only when it is switched on there
        if (sink && config.audioFeedback) {
            feedback.play(sink.index);
        }
    }
    function nameOf(object) {
        const port = object.ports && object.ports.length > 0 ? object.ports[object.activePortIndex] : null;
        return object.description || (port ? port.description : "") || object.name;
    }

    GlobalConfig { id: config }
    VolumeFeedback { id: feedback }
    PulseObjectFilterModel {
        id: outputModel
        filterOutInactiveDevices: true
        sourceModel: SinkModel {}
    }
    PulseObjectFilterModel {
        id: inputModel
        filterOutInactiveDevices: true
        filterVirtualDevices: true
        sourceModel: SourceModel {}
    }
    PulseObjectFilterModel {
        id: appModel
        filters: [{ role: "VirtualStream", value: false }]
        sourceModel: SinkInputModel {}
    }
}
