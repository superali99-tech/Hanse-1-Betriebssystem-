import QtQuick
import QtQuick.Layouts
import Nova

Page {
    title: qsTr("Privacy and security")
    Component.onCompleted: Privacy.refresh()
    readonly property var times: [1, 2, 5, 10, 15, 30, 60, 0].map(m => ({ value: m, text: m === 0 ? qsTr("Never") : m === 1 ? qsTr("1 minute") : m === 60 ? qsTr("1 hour") : qsTr("%1 minutes").arg(m) }))

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 92
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 16
            Tile { size: 50; tint: Theme.ok; name: "security-high-symbolic" }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Label { text: qsTr("NovaOS collects nothing about you"); font.pixelSize: 17; font.weight: Font.Bold; Layout.fillWidth: true }
                Label { text: qsTr("No advertising, no usage statistics, no account that is needed. Neo AI runs on this PC."); muted: true; Layout.fillWidth: true }
            }
        }
    }
    Card {
        title: qsTr("Lock the screen")
        Entry { title: qsTr("Lock by itself after"); Pick { name: qsTr("Lock by itself after"); at: Privacy.data.lock; choices: times.some(t => t.value === Privacy.data.lock) ? times : times.concat([{ value: Privacy.data.lock, text: qsTr("%1 minutes").arg(Privacy.data.lock) }]); onPicked: v => Privacy.setLock(v) } }
        Entry { title: qsTr("Password after sleep mode"); hint: qsTr("Recommended for laptops"); Toggle { on: Privacy.data.lockWake; name: qsTr("Password after sleep mode"); onSwitched: on => Privacy.setLockWake(on) } }
        Entry { title: qsTr("Lock now"); hint: qsTr("Windows key and L"); Push { text: qsTr("Lock"); glyph: "lock-symbolic,object-locked-symbolic"; onClicked: System.open("loginctl", ["lock-session"]) } }
    }
    Card {
        title: qsTr("Protection")
        Entry {
            icon: "security-high-symbolic"
            title: qsTr("Firewall")
            warn: Privacy.data.firewall === "no"
            hint: Privacy.data.firewall === "yes" ? qsTr("On – nobody gets in from outside without being asked") : Privacy.data.firewall === "no" ? qsTr("Off") : ""
            link: true
            onClicked: System.open("systemsettings", ["kcm_firewall"])
        }
        Entry { icon: "system-software-update-symbolic"; title: qsTr("Security updates"); hint: qsTr("NovaOS looks for them by itself"); link: true; onClicked: window.open("update") }
    }
    Card {
        title: qsTr("Traces on this PC")
        Entry { title: qsTr("Remember recently used files"); hint: qsTr("For the start menu and the file manager, only on this PC"); Toggle { on: Privacy.data.history; name: qsTr("Remember recently used files"); onSwitched: on => Privacy.setHistory(on) } }
        Entry { title: qsTr("Forget all of them"); Push { text: qsTr("Delete list"); bad: true; onClicked: { Privacy.clearHistory(); System.toast(qsTr("The list is empty now")) } } }
        Entry { title: qsTr("Fast file search"); hint: qsTr("NovaOS keeps a list of your files so that the search finds them at once"); Toggle { on: Privacy.data.index; name: qsTr("Fast file search"); onSwitched: on => Privacy.setIndex(on) } }
    }
}
