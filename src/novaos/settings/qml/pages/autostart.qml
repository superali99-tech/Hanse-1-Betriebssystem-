import QtQuick
import Nova

Page {
    title: qsTr("Autostart")
    hint: qsTr("These apps start when you sign in. Fewer of them = the desktop is there sooner.")
    parentTitle: qsTr("Apps")
    Component.onCompleted: Apps.refresh()
    Card {
        Repeater {
            model: Apps.data.start
            Entry {
                id: app
                required property var modelData
                leading: Glyph { name: app.modelData.icon + ",application-x-executable"; size: 30 }
                title: modelData.name
                Round { visible: app.modelData.own; glyph: "user-trash-symbolic"; tip: qsTr("Remove from this list"); onClicked: Apps.dropStart(app.modelData.id) }
                Toggle { on: app.modelData.on; name: app.modelData.name; onSwitched: on => Apps.setStart(app.modelData.id, on) }
            }
        }
        Entry { visible: Apps.data.ready && Apps.data.start.length === 0; title: qsTr("Nothing starts by itself") }
    }
    Card {
        Entry {
            icon: "list-add-symbolic"
            title: qsTr("Add an app")
            Pick { name: qsTr("Add an app"); implicitWidth: 260; choices: [{ value: "", text: qsTr("Choose …") }].concat(Apps.data.all); at: ""; onPicked: v => Apps.addStart(v) }
        }
    }
}
