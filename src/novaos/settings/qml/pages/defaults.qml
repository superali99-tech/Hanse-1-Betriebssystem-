import QtQuick
import Nova

Page {
    title: qsTr("Default apps")
    hint: qsTr("Which app opens what")
    parentTitle: qsTr("Apps")
    Component.onCompleted: Apps.refresh()
    Card {
        Repeater {
            model: Apps.data.defaults.length
            Entry {
                readonly property var one: Apps.data.defaults[index] ?? ({ title: "", icon: "", choices: [], at: "", key: "" })
                icon: one.icon
                title: one.title
                hint: one.choices.length ? "" : qsTr("No app for this is installed")
                Pick { visible: one.choices.length > 0; name: one.title; implicitWidth: 260; choices: one.choices; at: one.at; onPicked: v => Apps.setDefault(one.key, v) }
            }
        }
    }
    Card { Entry { icon: "configure"; title: qsTr("Every single type of file"); link: true; onClicked: System.open("systemsettings", ["kcm_filetypes"]) } }
}
