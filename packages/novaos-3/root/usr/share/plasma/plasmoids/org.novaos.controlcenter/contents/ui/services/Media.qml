// What is playing right now (browser, music app, video) - MPRIS.
import QtQuick
import org.kde.plasma.private.mpris as Mpris

QtObject {
    id: media

    readonly property var player: model.currentPlayer
    readonly property bool available: !!player && title !== "" && player.playbackStatus !== Mpris.PlaybackStatus.Stopped
    readonly property bool playing: !!player && player.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property string title: player ? player.track : ""
    readonly property string artist: player ? (player.artist || player.identity) : ""
    readonly property string cover: player ? player.artUrl : ""
    readonly property string appIcon: player ? player.iconName : ""
    readonly property bool canNext: !!player && player.canGoNext
    readonly property bool canPrevious: !!player && player.canGoPrevious

    function playPause() { player.PlayPause(); }
    function next() { player.Next(); }
    function previous() { player.Previous(); }
    function raise() {
        if (player && player.canRaise) {
            player.Raise();
        }
    }

    readonly property Mpris.Mpris2Model model: Mpris.Mpris2Model {}
}
