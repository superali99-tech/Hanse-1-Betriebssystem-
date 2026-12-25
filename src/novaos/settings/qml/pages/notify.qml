import QtQuick
import Nova

Page {
    title: qsTr("Messages")
    parentTitle: qsTr("System")
    Component.onCompleted: Messages.refresh()

    Card {
        Entry {
            icon: "notifications-disabled-symbolic"
            title: qsTr("Do not disturb")
            hint: qsTr("Messages are collected quietly and do not pop up")
            Toggle { on: Messages.data.quiet; name: qsTr("Do not disturb"); onSwitched: on => Messages.setQuiet(on) }
        }
    }
    Card {
        Entry {
            title: qsTr("Place on the screen")
            Pick {
                name: qsTr("Place on the screen")
                at: Messages.data.place
                choices: [{ value: "BottomRight", text: qsTr("Bottom right") }, { value: "BottomLeft", text: qsTr("Bottom left") }, { value: "BottomCenter", text: qsTr("Bottom centre") },
                          { value: "TopRight", text: qsTr("Top right") }, { value: "TopLeft", text: qsTr("Top left") }, { value: "TopCenter", text: qsTr("Top centre") }]
                onPicked: v => Messages.setPlace(v)
            }
        }
        Entry {
            title: qsTr("They disappear after")
            Pick { name: qsTr("They disappear after"); at: Messages.data.seconds; choices: [3, 5, 8, 12, 20].map(s => ({ value: s, text: qsTr("%1 seconds").arg(s) })); onPicked: v => Messages.setSeconds(v) }
        }
        Entry { title: qsTr("Try it"); Push { text: qsTr("Send a message"); onClicked: System.open("notify-send", ["-a", "NovaOS", "-i", "dialog-information", qsTr("This is a message"), qsTr("It looks like this.")]) } }
    }
    Card {
        Entry { icon: "configure"; title: qsTr("Messages of each app"); hint: qsTr("Which app may show messages and make a sound"); link: true; onClicked: System.open("systemsettings", ["kcm_notifications"]) }
    }
}
