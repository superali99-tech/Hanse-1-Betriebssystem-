import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: page
    widest: 860
    readonly property var d: AppUpdates.data
    readonly property int open: d.updates.filter(u => !["done", "run", "wait"].includes(AppUpdates.jobs[u.id]?.state)).length
    readonly property int done: d.updates.filter(u => AppUpdates.jobs[u.id]?.state === "done").length
    readonly property var apps: d.updates.filter(u => u.id !== "blocks")
    readonly property int ready: apps.filter(u => AppUpdates.jobs[u.id]?.state === "done").length

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: Math.max(104, top.implicitHeight + 40)
        radius: 20
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            id: top
            anchors { left: parent.left; right: parent.right; margins: 24; verticalCenter: parent.verticalCenter }
            spacing: 18
            Ring {
                implicitWidth: 60
                implicitHeight: 60
                thick: 5
                turning: !page.d.ready || AppUpdates.busy && page.d.updates.length === 0
                value: page.d.updates.length ? page.done / page.d.updates.length : 1
                color: page.d.updates.length && page.done < page.d.updates.length ? Theme.accent : Theme.ok
                Glyph { anchors.centerIn: parent; size: 26; color: page.d.updates.length && page.done < page.d.updates.length ? Theme.accentText : Theme.ok; name: page.d.updates.length && page.done < page.d.updates.length ? "download-symbolic" : "checkmark-symbolic" }
            }
            ColumnLayout {
                spacing: 3
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true
                    font.pixelSize: 21
                    font.weight: Font.Bold
                    text: !page.d.ready ? qsTr("Searching for app updates …")
                        : AppUpdates.busy ? qsTr("Apps are being updated")
                        : page.done > 0 && page.open === 0 ? qsTr("All apps are up to date again")
                        : page.d.count === 0 && page.d.updates.length === 0 ? qsTr("All apps are up to date")
                        : page.d.count === 1 ? qsTr("1 app has an update") : page.d.count === 0 ? qsTr("Building blocks for apps have an update") : qsTr("%1 apps have an update").arg(page.d.count)
                }
                Label { Layout.fillWidth: true; muted: true; font.pixelSize: 13; text: AppUpdates.busy ? qsTr("%1 of %2 done. You can go on using your apps.").arg(page.ready).arg(page.apps.length) : page.d.checked !== "" ? qsTr("Last search: %1").arg(page.d.checked) : "" }
            }
            Push { main: true; implicitHeight: 40; visible: page.open > 0 && page.d.updates.length > 1; text: qsTr("Update all"); onClicked: AppUpdates.updateAll() }
            Push { implicitHeight: 40; visible: page.done > 0 && !AppUpdates.busy; text: qsTr("Tidy up"); onClicked: AppUpdates.tidy() }
        }
    }

    Repeater {
        model: page.d.updates
        AppRow { Layout.fillWidth: true }
    }

    Card {
        Entry {
            icon: "view-refresh-symbolic"
            title: qsTr("Update apps by themselves")
            hint: qsTr("Once a day in the background, never over the internet of a phone")
            Toggle { name: qsTr("Update apps by themselves"); on: page.d.auto; onSwitched: on => AppUpdates.setAuto(on) }
        }
        Entry { leading: Glyph { name: "nova-store"; size: 30 } title: qsTr("Nova Store"); hint: qsTr("Get more apps"); link: true; onClicked: System.open("nova-store") }
    }

    Card {
        visible: page.d.recent.length > 0
        title: qsTr("Updated recently")
        Repeater {
            model: page.d.recent
            Entry {
                id: old
                required property var modelData
                title: modelData.title
                hint: [modelData.version, modelData.auto ? qsTr("by itself") : ""].filter(t => t).join("  ·  ")
                leading: Glyph { name: [old.modelData.icon, old.modelData.theme, "application-x-executable"].filter(n => n).join(","); size: 30 }
                Label { text: old.modelData.when; muted: true; font.pixelSize: 12 }
            }
        }
    }
}
