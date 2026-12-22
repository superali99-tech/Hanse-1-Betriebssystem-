// Start page: time, tiles, sliders, music.
import QtQuick
import QtQuick.Layouts
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

FocusScope {
    id: home

    required property var cc
    signal open(string name)

    implicitHeight: column.implicitHeight

    // dark design and night light need a moment: show the new state at once
    property int wantDark: -1
    property int wantNight: -1
    readonly property bool dark: wantDark >= 0 ? wantDark === 1 : cc.dark
    readonly property bool night: wantNight >= 0 ? wantNight === 1 : cc.display !== null && cc.display.nightOn
    Timer { id: darkDone; interval: 5000; onTriggered: home.wantDark = -1 }
    Timer { id: nightDone; interval: 3000; onTriggered: home.wantNight = -1 }

    function setDark(on) {
        wantDark = on ? 1 : 0;
        darkDone.restart();
        cc.runner.run(cc.helper + " dark " + (on ? "on" : "off"));
    }
    function setNight(on) {
        wantNight = on ? 1 : 0;
        nightDone.restart();
        if (cc.display.nightScheduled) {
            cc.display.pauseNight();
        } else {
            cc.runner.run(cc.helper + " nightlight " + (on ? "on" : "off"));
        }
    }
    function duration(minutes) {
        const h = Math.floor(minutes / 60), m = minutes % 60;
        return (h > 0 ? h + cc.tr(" Std.", " h") : "") + (h > 0 && m > 0 ? " " : "") + (m > 0 || h === 0 ? m + cc.tr(" Min.", " min") : "");
    }

    property date now: new Date()
    Timer {
        interval: 1000
        repeat: true
        triggeredOnStart: true
        running: home.cc.expanded
        onTriggered: home.now = new Date()
    }

    ColumnLayout {
        id: column
        width: parent.width
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 4
            Layout.bottomMargin: 2
            spacing: 8

            ColumnLayout {
                Layout.fillWidth: true
                spacing: -2
                PlasmaComponents.Label {
                    text: home.now.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
                    font.pixelSize: 31
                    font.weight: Font.DemiBold
                    font.letterSpacing: -0.5
                    textFormat: Text.PlainText
                }
                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: home.now.toLocaleDateString(Qt.locale(), home.cc.tr("dddd, d. MMMM", "dddd, MMMM d"))
                    opacity: 0.75
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
            }
            RoundButton {
                iconName: "camera-photo-symbolic"
                text: home.cc.tr("Bildschirmfoto", "Screenshot")
                onClicked: home.cc.start(home.cc.helper + " screenshot")
            }
            RoundButton {
                iconName: "configure-symbolic"
                text: home.cc.tr("Einstellungen", "Settings")
                onClicked: home.cc.start(home.cc.helper + " settings")
            }
            RoundButton {
                visible: home.cc.session !== null
                enabled: visible && home.cc.session.canLock
                iconName: "system-lock-screen-symbolic"
                text: home.cc.tr("Sperren", "Lock")
                onClicked: {
                    home.cc.close();
                    home.cc.session.lock();
                }
            }
            RoundButton {
                visible: home.cc.session !== null
                iconName: "system-shutdown-symbolic"
                text: home.cc.tr("Ausschalten oder neu starten", "Shut down or restart")
                onClicked: {
                    home.cc.close();
                    home.cc.session.leave();
                }
            }
        }

        GridLayout {
            id: grid
            Layout.fillWidth: true
            columns: 2
            columnSpacing: 10
            rowSpacing: 10
            readonly property bool odd: (netTile.visible + btTile.visible + darkTile.visible + nightTile.visible) % 2 === 1

            Tile {
                id: netTile
                readonly property var net: home.cc.net
                readonly property bool wifi: net !== null && net.wifiAvailable
                visible: net !== null
                iconName: net ? net.iconName : ""
                text: wifi ? "WLAN" : "Internet"
                subtitle: {
                    if (!net) {
                        return "";
                    }
                    if (wifi && !net.wifiOn && !net.cableName) {
                        return net.flightMode ? home.cc.tr("Flugmodus", "Flight mode") : home.cc.tr("Aus", "Off");
                    }
                    if (net.loginPage) {
                        return home.cc.tr("Anmeldung nötig", "Sign-in needed");
                    }
                    if (net.wifiName) {
                        return net.wifiName;
                    }
                    if (net.connecting) {
                        return home.cc.tr("Verbinden …", "Connecting …");
                    }
                    if (net.cableName) {
                        return home.cc.tr("Kabel verbunden", "Cable connected");
                    }
                    return home.cc.tr("Nicht verbunden", "Not connected");
                }
                on: net !== null && (wifi ? net.wifiOn : net.cableName !== "")
                busy: net !== null && net.connecting
                moreText: home.cc.tr("Netzwerke anzeigen", "Show networks")
                onClicked: {
                    if (wifi) {
                        net.setWifi(!net.wifiOn);
                    } else {
                        home.open("wifi");
                    }
                }
                onOpened: home.open("wifi")
            }
            Tile {
                id: btTile
                readonly property var bt: home.cc.bt
                visible: bt !== null && bt.available
                iconName: bt ? bt.iconName : ""
                text: "Bluetooth"
                subtitle: !bt || !bt.on ? home.cc.tr("Aus", "Off")
                    : bt.connected.length === 1 ? bt.connected[0].name
                    : bt.connected.length > 1 ? bt.connected.length + home.cc.tr(" Geräte", " devices")
                    : home.cc.tr("An", "On")
                on: bt !== null && bt.on
                moreText: home.cc.tr("Geräte anzeigen", "Show devices")
                onClicked: bt.setOn(!bt.on)
                onOpened: home.open("bluetooth")
            }
            Tile {
                id: darkTile
                visible: home.cc.runner !== null
                iconName: "weather-clear-night-symbolic"
                text: home.cc.tr("Dunkles Design", "Dark design")
                subtitle: home.dark ? home.cc.tr("An", "On") : home.cc.tr("Aus", "Off")
                on: home.dark
                onClicked: home.setDark(!home.dark)
            }
            Tile {
                id: nightTile
                Layout.columnSpan: grid.odd ? 2 : 1
                visible: home.cc.display !== null && home.cc.display.nightAvailable && home.cc.runner !== null
                iconName: "redshift-status-on-symbolic"
                text: home.cc.tr("Nachtlicht", "Night light")
                subtitle: !home.night ? home.cc.tr("Aus", "Off")
                    : home.cc.display.nightScheduled && !home.cc.display.nightActive ? home.cc.tr("Ab Abend", "At night")
                    : home.cc.tr("An", "On")
                on: home.night
                moreText: home.cc.tr("Zeitplan einstellen", "Set a schedule")
                onClicked: home.setNight(!home.night)
                onOpened: {
                    home.cc.close();
                    KCMUtils.KCMLauncher.openSystemSettings("kcm_nightlight");
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            visible: quietTile.visible || awakeTile.visible || saverTile.visible || flightTile.visible

            SmallTile {
                id: quietTile
                visible: home.cc.quiet !== null && home.cc.quiet.available
                iconName: on ? "notifications-disabled-symbolic" : "notifications-symbolic"
                text: home.cc.tr("Nicht stören", "Silent")
                on: home.cc.quiet !== null && home.cc.quiet.on
                onClicked: home.cc.quiet.setOn(!on)
            }
            SmallTile {
                id: awakeTile
                visible: home.cc.power !== null
                iconName: "system-suspend-inhibited-symbolic"
                text: home.cc.tr("Wach bleiben", "Stay awake")
                on: home.cc.power !== null && home.cc.power.awake
                onClicked: home.cc.power.setAwake(!on, home.cc.tr("Im Kontrollzentrum eingeschaltet", "Switched on in the control center"))
            }
            SmallTile {
                id: saverTile
                visible: home.cc.power !== null && home.cc.power.saverAvailable
                iconName: "battery-profile-powersave-symbolic"
                text: home.cc.tr("Strom sparen", "Save power")
                on: home.cc.power !== null && home.cc.power.saverOn
                onClicked: home.cc.power.setSaver(!on)
            }
            SmallTile {
                id: flightTile
                visible: home.cc.net !== null && home.cc.net.wifiAvailable
                iconName: "network-flightmode-on-symbolic"
                text: home.cc.tr("Flugmodus", "Flight mode")
                on: home.cc.net !== null && home.cc.net.flightMode
                onClicked: home.cc.net.setFlightMode(!on)
            }
        }

        Repeater {
            model: home.cc.display !== null && home.cc.display.brightnessAvailable ? home.cc.display.displays : null
            BigSlider {
                required property int index
                required property string displayName
                required property string label
                required property int brightness
                required property int maxBrightness
                Layout.fillWidth: true
                visible: index < 2
                iconName: "brightness-high-symbolic"
                Accessible.name: home.cc.tr("Helligkeit", "Brightness") + " " + label
                from: 1
                current: maxBrightness > 0 ? 100 * brightness / maxBrightness : 0
                onChanged: to => home.cc.display.setBrightness(displayName, to * maxBrightness / 100)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: home.cc.audio !== null && home.cc.audio.available
            BigSlider {
                Layout.fillWidth: true
                iconName: home.cc.audio ? home.cc.audio.iconName : ""
                label: home.cc.tr("Lautstärke", "Volume")
                current: home.cc.audio ? Math.min(100, home.cc.audio.percent) : 0
                dimmed: home.cc.audio !== null && home.cc.audio.muted
                iconButton: true
                iconText: dimmed ? home.cc.tr("Ton an", "Sound on") : home.cc.tr("Ton aus", "Sound off")
                onIconClicked: home.cc.audio.toggleMute()
                onChanged: to => home.cc.audio.setVolume(home.cc.audio.sink, to)
                onFinished: home.cc.audio.beep()
            }
            RoundButton {
                implicitWidth: 46
                implicitHeight: 46
                iconName: "go-next-symbolic"
                iconSize: 16
                text: home.cc.tr("Lautsprecher und Apps", "Speakers and apps")
                onClicked: home.open("sound")
            }
        }

        MediaCard {
            Layout.fillWidth: true
            visible: home.cc.media !== null && home.cc.media.available
            cc: home.cc
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 6
            Layout.rightMargin: 6
            spacing: 6
            visible: home.cc.battery !== null && home.cc.battery.available
            Kirigami.Icon {
                implicitWidth: 18
                implicitHeight: 18
                source: home.cc.battery ? home.cc.battery.iconName : ""
                isMask: true
                color: Kirigami.Theme.textColor
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                opacity: 0.8
                elide: Text.ElideRight
                textFormat: Text.PlainText
                text: {
                    const b = home.cc.battery;
                    if (!b) {
                        return "";
                    }
                    const parts = [b.percent + " %"];
                    if (b.charging) {
                        parts.push(home.cc.tr("wird geladen", "charging") + (b.minutes > 0 ? home.cc.tr(", voll in ", ", full in ") + home.duration(b.minutes) : ""));
                    } else if (b.pluggedIn) {
                        parts.push(home.cc.tr("am Strom", "plugged in"));
                    } else if (b.minutes > 0) {
                        parts.push(home.cc.tr("noch etwa ", "about ") + home.duration(b.minutes) + home.cc.tr("", " left"));
                    }
                    return parts.join(" · ");
                }
            }
        }
    }
}
