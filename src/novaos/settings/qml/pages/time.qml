import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Time and language")
    Component.onCompleted: Region.refresh()
    property date now: new Date()
    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 116
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        Column {
            x: 24
            anchors.verticalCenter: parent.verticalCenter
            spacing: 2
            Label { text: Qt.formatTime(root.now, Qt.locale().timeFormat(Locale.ShortFormat)); font.pixelSize: 38; font.weight: Font.Bold }
            Label { text: root.now.toLocaleDateString(Qt.locale(), Locale.LongFormat); muted: true }
        }
    }
    Card {
        title: qsTr("Date and time")
        Entry { title: qsTr("Set the clock by the internet"); hint: Region.data.auto && Region.data.synced ? qsTr("The clock is right") : ""; Toggle { on: Region.data.auto; name: qsTr("Set the clock by the internet"); onSwitched: on => Region.setAuto(on) } }
        Entry { title: qsTr("Time zone"); Label { text: { const z = Region.data.zones.find(z => z.value === Region.data.zone); return z ? z.text : Region.data.zone } muted: true } Push { text: qsTr("Change"); onClicked: { places.open(); find.forceActiveFocus() } } }
        Entry { icon: "configure"; title: qsTr("Set the clock by hand"); link: true; onClicked: System.open("systemsettings", ["kcm_clock"]) }
    }
    Card {
        title: qsTr("Language")
        note: Region.data.changed ? qsTr("The new language is there after the next sign in.") : ""
        Entry {
            title: qsTr("Language of NovaOS")
            Pick { name: qsTr("Language of NovaOS"); implicitWidth: 280; choices: Region.data.languages; at: Region.data.language.replace(/utf-?8$/i, "UTF-8"); onPicked: v => Region.setLanguage(v) }
        }
        Entry { icon: "configure"; title: qsTr("More languages, currency, units"); link: true; onClicked: System.open("systemsettings", ["kcm_regionandlang"]) }
    }
    Card {
        title: qsTr("Keyboard")
        Entry { title: qsTr("Keyboard layout"); hint: qsTr("Are Y and Z swapped, are the umlauts missing? Then it is the wrong one."); Pick { name: qsTr("Keyboard layout"); implicitWidth: 220; choices: Region.data.keyboards; at: Region.data.keyboard; onPicked: v => Region.setKeyboard(v) } }
        Entry { title: qsTr("Try it here"); Field { placeholderText: "Y Z Ä Ö Ü ß @"; implicitWidth: 220 } }
        Entry { icon: "configure"; title: qsTr("Several layouts, shortcuts"); link: true; onClicked: System.open("systemsettings", ["kcm_keyboard"]) }
    }

    Sheet {
        id: places
        title: qsTr("Time zone")
        icon: "clock-symbolic"
        width: Math.min(480, parent.width - 40)
        Field { id: find; Layout.fillWidth: true; glyph: "search-symbolic"; clearable: true; placeholderText: qsTr("City, for example Berlin") }
        ListView {
            id: list
            Layout.fillWidth: true
            implicitHeight: 300
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: { const t = find.text.trim().toLowerCase(); return places.visible ? Region.data.zones.filter(z => t === "" || z.text.toLowerCase().includes(t)) : [] }
            delegate: Rectangle {
                id: zone
                required property var modelData
                width: list.width
                height: 38
                radius: 9
                color: over.containsMouse ? Theme.hover : "transparent"
                Label { x: 12; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 24; text: zone.modelData.text; strong: zone.modelData.value === Region.data.zone; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; onClicked: { places.close(); Region.setZone(zone.modelData.value) } }
            }
        }
        onClosed: find.clear()
        buttons: Push { text: qsTr("Cancel"); onClicked: places.close() }
    }
}
