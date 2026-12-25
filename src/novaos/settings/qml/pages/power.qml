import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Battery and energy")
    parentTitle: qsTr("System")
    Component.onCompleted: Power.refresh()
    Timer { interval: 5000; running: true; repeat: true; onTriggered: Power.refresh() }
    readonly property var bat: Power.data.battery
    readonly property var times: [1, 2, 5, 10, 15, 20, 30, 45, 60, 120, 0].map(m => ({ value: m, text: m === 0 ? qsTr("Never") : m === 1 ? qsTr("1 minute") : m === 60 ? qsTr("1 hour") : m === 120 ? qsTr("2 hours") : qsTr("%1 minutes").arg(m) }))
    function with_(m) { return times.some(t => t.value === m) ? times : times.concat([{ value: m, text: qsTr("%1 minutes").arg(m) }]) }

    Rectangle {
        visible: root.bat.there
        Layout.fillWidth: true
        implicitHeight: 136
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 22
            Ring {
                Layout.preferredWidth: 96
                Layout.preferredHeight: 96
                value: (root.bat.percent ?? 0) / 100
                color: root.bat.percent <= 15 && root.bat.state === "discharging" ? Theme.bad : root.bat.state === "discharging" ? Theme.accent : Theme.ok
                Glyph { anchors.centerIn: parent; size: 34; color: Theme.text; name: root.bat.state === "discharging" ? "battery-full-symbolic" : "battery-full-charging-symbolic" }
            }
            ColumnLayout {
                spacing: 2
                Layout.fillWidth: true
                Label { text: (root.bat.percent ?? 0) + " %"; font.pixelSize: 30; font.weight: Font.Bold }
                Label { text: root.bat.text ?? ""; muted: true; Layout.fillWidth: true }
                Label { visible: text !== ""; muted: true; font.pixelSize: 12; Layout.fillWidth: true
                    text: [root.bat.watts ? qsTr("%1 watts").arg(root.bat.watts) : "", root.bat.health ? qsTr("Condition of the battery: %1 %").arg(root.bat.health) : "", root.bat.cycles ? qsTr("%1 charging cycles").arg(root.bat.cycles) : ""].filter(t => t).join("  ·  ") }
            }
        }
    }
    Card {
        visible: Power.data.profiles.length > 1
        title: qsTr("Energy mode")
        Entry {
            title: Power.data.profile === "power-saver" ? qsTr("The battery lasts longer") : Power.data.profile === "performance" ? qsTr("Full speed, louder and warmer") : qsTr("The right mixture for every day")
            Segments {
                at: Power.data.profile
                choices: [{ value: "power-saver", text: qsTr("Save"), icon: "battery-profile-powersave-symbolic" }, { value: "balanced", text: qsTr("Balanced"), icon: "battery-profile-balanced-symbolic" },
                          { value: "performance", text: qsTr("Fast"), icon: "battery-profile-performance-symbolic" }].filter(c => Power.data.profiles.includes(c.value))
                onPicked: v => Power.setProfile(v)
            }
        }
    }
    Repeater {
        model: root.bat.there ? ["AC", "Battery"] : ["AC"]
        Card {
            id: card
            required property string modelData
            title: !root.bat.there ? qsTr("When nobody uses the PC") : modelData === "AC" ? qsTr("When nobody uses the PC – with power cable") : qsTr("When nobody uses the PC – on battery")
            Entry { title: qsTr("Turn off the screen after"); Pick { name: qsTr("Turn off the screen after"); at: Power.data["screen" + card.modelData]; choices: root.with_(at); onPicked: v => Power.setScreenOff(card.modelData, v) } }
            Entry { visible: Power.data.canSleep; title: qsTr("Sleep mode after"); Pick { name: qsTr("Sleep mode after"); at: Power.data["sleep" + card.modelData]; choices: root.with_(at); onPicked: v => Power.setSleep(card.modelData, v) } }
        }
    }
    Card {
        title: qsTr("Buttons and lid")
        Entry {
            title: qsTr("The power button")
            Pick {
                name: qsTr("The power button")
                at: Power.data.button
                choices: [{ value: 16, text: qsTr("asks what to do") }, { value: 1, text: qsTr("sleep mode") }, { value: 8, text: qsTr("shuts down") }, { value: 64, text: qsTr("turns off the screen") }, { value: 0, text: qsTr("does nothing") }]
                onPicked: v => Power.setButton(v)
            }
        }
        Entry {
            visible: Power.data.lid
            title: qsTr("Closing the lid")
            Pick {
                name: qsTr("Closing the lid")
                at: Power.data.lidAction
                choices: [{ value: 1, text: qsTr("sleep mode") }, { value: 64, text: qsTr("turns off the screen") }, { value: 32, text: qsTr("locks the screen") }, { value: 8, text: qsTr("shuts down") }, { value: 0, text: qsTr("does nothing") }]
                onPicked: v => Power.setLid(v)
            }
        }
    }
}
