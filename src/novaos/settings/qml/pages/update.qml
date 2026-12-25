// The state of the updates and what happens by itself; everything else is in the update center (nova-updates).
import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: page
    title: qsTr("NovaOS Update")
    readonly property var d: Updates.data
    readonly property bool idle: !Updates.job.kind
    Component.onCompleted: Updates.refresh()

    Card {
        pad: 22
        RowLayout {
            spacing: 22
            Ring {
                implicitWidth: 84
                implicitHeight: 84
                thick: 7
                turning: !page.d.ready || !page.idle
                value: page.d.state === "found" ? 0 : 1
                color: page.d.state === "fresh" ? Theme.ok : Theme.accent
                Glyph { anchors.centerIn: parent; size: 34; color: page.d.state === "fresh" ? Theme.ok : Theme.accentText; name: page.d.state === "fresh" ? "checkmark-symbolic" : page.d.state === "ready" || page.d.state === "restart" ? "system-reboot-symbolic" : "system-software-update-symbolic" }
            }
            ColumnLayout {
                spacing: 4
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true
                    font.pixelSize: 20
                    font.weight: Font.Bold
                    text: !page.d.ready || !page.idle ? qsTr("Searching for updates …")
                        : page.d.state === "found" ? (page.d.count === 1 ? qsTr("1 update is here") : qsTr("%1 updates are here").arg(page.d.count))
                        : page.d.state === "ready" ? qsTr("The update is ready") : page.d.state === "restart" ? qsTr("Done – please restart") : qsTr("Everything is up to date")
                }
                Label { Layout.fillWidth: true; muted: true; font.pixelSize: 13; text: [page.d.name, page.d.build, page.d.checked !== "" ? qsTr("Last search: %1").arg(page.d.checked) : ""].filter(t => t).join("  ·  ") }
                Label { Layout.fillWidth: true; visible: page.d.problem !== ""; color: Theme.warn; font.pixelSize: 12; text: page.d.problem }
                Flow {
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    spacing: 8
                    Push { main: true; text: qsTr("Open the update center"); onClicked: System.open("nova-updates") }
                    Push { visible: page.d.state === "fresh"; enabled: page.idle; text: qsTr("Search now"); onClicked: Updates.search() }
                }
            }
        }
    }

    Card {
        title: qsTr("By itself")
        Entry {
            icon: "system-software-update-symbolic"
            title: qsTr("Search and load")
            hint: page.d.days ? qsTr("In the background; it is installed when you restart") : qsTr("Only when you search yourself")
            Pick {
                name: qsTr("Search and load")
                enabled: page.idle
                at: page.d.days
                choices: [1, 3, 7, 14, 30].concat([1, 3, 7, 14, 30, 0].includes(page.d.days) ? [] : [page.d.days]).map(n => ({ value: n, text: n === 1 ? qsTr("Every day") : qsTr("Every %1 days").arg(n) }))
                        .concat([{ value: 0, text: qsTr("Never") }])
                onPicked: value => Updates.setDays(value)
            }
        }
        Entry {
            icon: "security-high-symbolic"
            title: qsTr("Security updates every day")
            hint: qsTr("Closes gaps at once, without a restart")
            Toggle { name: qsTr("Security updates every day"); enabled: page.idle; on: page.d.daily; onSwitched: on => Updates.setDaily(on) }
        }
    }

    Card {
        Entry { icon: "applications-all-symbolic"; title: qsTr("App updates"); hint: qsTr("Apps of the Nova Store and of NovaOS"); link: true; onClicked: System.open("nova-updates", ["--page", "apps"]) }
        Entry { icon: "view-history-symbolic"; title: qsTr("What was updated when"); link: true; onClicked: System.open("nova-updates", ["--page", "history"]) }
    }
}
