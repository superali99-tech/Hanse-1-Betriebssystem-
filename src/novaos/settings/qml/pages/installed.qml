import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Installed apps")
    parentTitle: qsTr("Apps")
    Component.onCompleted: Apps.refresh()
    readonly property var shown: { const t = find.text.trim().toLowerCase(); return Apps.data.installed.filter(a => t === "" || a.name.toLowerCase().includes(t)) }

    Field { id: find; Layout.fillWidth: true; glyph: "search-symbolic"; clearable: true; placeholderText: qsTr("Find an app") }
    RowLayout { visible: !Apps.data.ready; spacing: 10; Spinner { size: 18; color: Theme.accent } Label { text: qsTr("Looking what is there …"); muted: true } }
    Card {
        visible: root.shown.length > 0
        Repeater {
            model: root.shown
            Entry {
                id: app
                required property var modelData
                leading: Glyph { name: app.modelData.icon + ",application-x-executable"; size: 34 }
                title: modelData.name
                hint: modelData.kind + (modelData.size ? "  ·  " + modelData.size : "")
                Push { text: qsTr("Open"); onClicked: Apps.open(app.modelData.id) }
                Push { visible: app.modelData.removable; text: qsTr("Remove"); bad: true; busy: Apps.data.removing === app.modelData.id; enabled: Apps.data.removing === ""; onClicked: { ask.app = app.modelData; ask.open() } }
            }
        }
    }
    Label { visible: Apps.data.ready && root.shown.length === 0; text: qsTr("No app with this name."); muted: true }
    Sheet {
        id: ask
        property var app: ({ name: "", id: "", size: "" })
        title: qsTr("Remove “%1”?").arg(app.name)
        icon: "user-trash-symbolic"
        tint: Theme.bad
        text: qsTr("The app is removed from this PC. You can get it again from the Nova Store at any time.")
        buttons: [ Push { text: qsTr("Cancel"); onClicked: ask.close() }, Push { text: qsTr("Remove"); bad: true; onClicked: { ask.close(); Apps.remove(ask.app.id) } } ]
    }
}
