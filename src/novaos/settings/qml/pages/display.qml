import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Nova

Page {
    id: root
    title: qsTr("Screen")
    readonly property var hours: Array.from({ length: 48 }, (_x, i) => { const t = String(Math.floor(i / 2)).padStart(2, "0") + (i % 2 ? ":30" : ":00"); return { value: t, text: t } })
    parentTitle: qsTr("System")
    Component.onCompleted: Display.refresh()
    Timer { interval: 4000; running: true; repeat: true; onTriggered: if (!keep.visible) Display.refresh() }

    Card {
        visible: Display.data.bright.length > 0
        title: qsTr("Brightness")
        Repeater {
            model: Display.data.bright.length
            Entry {
                readonly property var one: Display.data.bright[index] ?? ({ name: "", value: 0, id: "" })
                icon: "brightness-high-symbolic"
                title: one.name
                Slide { from: 1; unit: " %"; at: one.value; name: one.name; implicitWidth: 260; onMoved2: v => Display.setBright(one.id, v) }
            }
        }
    }

    // where the screens stand
    Rectangle {
        id: stage
        visible: Display.data.screens.length > 1
        Layout.fillWidth: true
        implicitHeight: 190
        radius: 14
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        readonly property var on: Display.data.screens.filter(s => s.on)
        readonly property real fromX: Math.min(...on.map(s => s.x))
        readonly property real fromY: Math.min(...on.map(s => s.y))
        readonly property real wide: Math.max(...on.map(s => s.x + s.width / s.scale * 100)) - fromX
        readonly property real high: Math.max(...on.map(s => s.y + s.height / s.scale * 100)) - fromY
        readonly property real k: Math.min((width - 60) / wide, 140 / high)
        Repeater {
            model: stage.on
            Rectangle {
                required property var modelData
                x: (stage.width - stage.wide * stage.k) / 2 + (modelData.x - stage.fromX) * stage.k
                y: (stage.height - stage.high * stage.k) / 2 + (modelData.y - stage.fromY) * stage.k
                width: modelData.width / modelData.scale * 100 * stage.k - 4
                height: modelData.height / modelData.scale * 100 * stage.k - 4
                radius: 8
                color: modelData.first ? Theme.accent : Theme.field
                border.width: 1
                border.color: Theme.line
                Label { anchors.centerIn: parent; width: parent.width - 8; horizontalAlignment: Text.AlignHCenter; text: modelData.title; strong: true; font.pixelSize: 12; color: modelData.first ? Theme.onAccent : Theme.text }
            }
        }
    }

    Repeater {
        model: Display.data.screens.length
        Card {
            id: card
            readonly property var s: Display.data.screens[index] ?? ({ sizes: [], rates: [], scales: [], title: "", id: "" })
            title: Display.data.screens.length > 1 ? s.title : ""
            Entry {
                visible: Display.data.screens.length > 1
                title: qsTr("Use this screen")
                Toggle { on: card.s.on; name: qsTr("Use this screen"); onSwitched: on => Display.setOn(card.s.id, on) }
            }
            Entry {
                visible: card.s.on && Display.data.screens.length > 1
                title: qsTr("Main screen")
                hint: qsTr("The taskbar and new windows appear here")
                Push { text: card.s.first ? qsTr("This is the main screen") : qsTr("Make it the main screen"); enabled: !card.s.first; onClicked: Display.setFirst(card.s.id) }
            }
            Entry {
                title: qsTr("Resolution")
                hint: qsTr("How sharp the picture is")
                off: !card.s.on || card.s.sizes.length < 2
                Pick { choices: card.s.sizes; at: card.s.size; name: qsTr("Resolution"); onPicked: v => { Display.setMode(card.s.id, v) } }
            }
            Entry {
                visible: card.s.rates.length > 1
                title: qsTr("Refresh rate")
                hint: qsTr("Higher is smoother, lower saves battery")
                Pick { choices: card.s.rates; at: card.s.rate; name: qsTr("Refresh rate"); onPicked: v => Display.setMode(card.s.id, v) }
            }
            Entry {
                visible: card.s.scalable === true
                title: qsTr("Scale")
                hint: qsTr("How large text, apps and signs are")
                Pick { choices: card.s.scales ?? []; at: card.s.scale; name: qsTr("Scale"); onPicked: v => Display.setScale(card.s.id, v) }
            }
            Entry {
                title: qsTr("Orientation")
                off: !card.s.on
                Pick {
                    name: qsTr("Orientation")
                    choices: [{ value: "none", text: qsTr("Landscape") }, { value: "left", text: qsTr("Upright, turned to the left") },
                              { value: "right", text: qsTr("Upright, turned to the right") }, { value: "inverted", text: qsTr("Upside down") }]
                    at: card.s.turn
                    onPicked: v => Display.setTurn(card.s.id, v)
                }
            }
        }
    }

    Card {
        title: qsTr("Night light")
        note: qsTr("Warm colours in the evening are kinder to the eyes.")
        Entry {
            icon: "redshift-status-on"
            title: qsTr("Night light")
            hint: !Display.data.night ? qsTr("Off") : Display.data.nightMode === "Constant" ? qsTr("On all the time") : Display.data.nightMode === "Times" ? qsTr("From %1 to %2").arg(Display.data.from).arg(Display.data.to) : qsTr("From sunset to sunrise")
            Toggle { on: Display.data.night; name: qsTr("Night light"); onSwitched: on => Display.setNight(on) }
        }
        Entry {
            visible: Display.data.night
            title: qsTr("When")
            Pick {
                name: qsTr("When")
                choices: [{ value: "Times", text: qsTr("At fixed times") }, { value: "Automatic", text: qsTr("Sunset to sunrise") }, { value: "Constant", text: qsTr("Always") }]
                at: Display.data.nightMode === "Location" ? "Automatic" : Display.data.nightMode
                onPicked: v => Display.setNightMode(v)
            }
        }
        Entry {
            visible: Display.data.night && Display.data.nightMode === "Times"
            title: qsTr("From – to")
            Pick { implicitWidth: 104; choices: root.hours; at: Display.data.from; name: qsTr("From"); onPicked: v => Display.setNightTimes(v, Display.data.to) }
            Label { text: "–"; muted: true }
            Pick { implicitWidth: 104; choices: root.hours; at: Display.data.to; name: qsTr("To"); onPicked: v => Display.setNightTimes(Display.data.from, v) }
        }
        Entry {
            visible: Display.data.night
            title: qsTr("Warmth")
            Slide {
                name: qsTr("Warmth")
                from: 0
                to: 100
                showValue: false
                implicitWidth: 260
                at: (6000 - Display.data.warm) / 40
                onMoved2: v => Display.setWarm(6000 - Math.round(v) * 40)
            }
        }
    }

    Sheet {
        id: keep
        property int left: 15
        title: qsTr("Keep this setting?")
        icon: "monitor-symbolic"
        text: qsTr("If you cannot see anything, just wait: it goes back in %1 seconds.").arg(left)
        closePolicy: T.Popup.NoAutoClose
        Timer { interval: 1000; running: keep.visible; repeat: true; onTriggered: if (--keep.left <= 0) { keep.close(); Display.back() } }
        buttons: [
            Push { text: qsTr("Go back"); onClicked: { keep.close(); Display.back() } },
            Push { text: qsTr("Keep"); main: true; focus: true; onClicked: keep.close() }
        ]
    }
    Connections { target: Display; function onAsked(seconds) { keep.left = seconds; keep.open() } }
}
