import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: page
    widest: 940
    readonly property var d: Updates.data
    readonly property bool idle: !Updates.job.kind
    readonly property bool wide: width > 820

    Hero { Layout.fillWidth: true }

    // a new NovaOS
    Item {
        visible: page.d.card.number !== undefined && Updates.job.kind !== "edition"
        Layout.fillWidth: true
        implicitHeight: Math.max(230, offer.implicitHeight + 52)
        Picture { anchors.fill: parent; radius: 20; path: page.d.card.picture ?? "" }
        Rectangle {
            anchors.fill: parent
            radius: 20
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "#e6070b14" }
                GradientStop { position: 1; color: "#40070b14" }
            }
        }
        ColumnLayout {
            id: offer
            x: 30
            y: 26
            width: Math.min(560, parent.width - 60)
            spacing: 6
            Text { text: qsTr("NEW"); color: "#9cc4ff"; font.pixelSize: 11; font.weight: Font.Bold; font.letterSpacing: 2.5 }
            Text { text: page.d.card.name ?? ""; color: "white"; font.pixelSize: 32; font.weight: Font.Bold; font.letterSpacing: -0.6 }
            Text { text: page.d.card.tagline ?? ""; visible: text !== ""; color: "white"; font.pixelSize: 15; font.weight: Font.DemiBold; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Repeater {
                model: page.d.card.points ?? []
                Text { required property string modelData; text: "·  " + modelData; color: Qt.rgba(1, 1, 1, 0.86); font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            }
            Push { main: true; Layout.topMargin: 10; implicitHeight: 42; enabled: page.idle; text: qsTr("Get %1").arg(page.d.card.name ?? ""); onClicked: ask.open() }
        }
    }

    GridLayout {
        Layout.fillWidth: true
        columns: page.wide ? 2 : 1
        columnSpacing: 16
        rowSpacing: 16

        // what is new
        Card {
            id: fresh
            readonly property bool coming: page.d.news.length > 0
            readonly property var points: coming ? page.d.news : page.d.here
            visible: points.length > 0
            title: coming ? qsTr("What the update brings") : qsTr("New in this version")
            pad: 18
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 3
            ColumnLayout {
                spacing: 11
                Repeater {
                    model: fresh.points
                    RowLayout {
                        id: point
                        required property string modelData
                        spacing: 12
                        Rectangle { implicitWidth: 7; implicitHeight: 7; radius: 3.5; color: Theme.accent; Layout.alignment: Qt.AlignTop; Layout.topMargin: 6 }
                        Label { text: point.modelData; Layout.fillWidth: true; lineHeight: 1.1 }
                    }
                }
                Push { Layout.topMargin: 4; text: qsTr("See all details"); onClicked: Updates.more() }
            }
        }

        ColumnLayout {
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 2
            Layout.fillWidth: true
            spacing: 16

            // what is in it
            Card {
                visible: page.d.areas.length > 0
                title: qsTr("In this update")
                pad: 14
                ColumnLayout {
                    spacing: 12
                    Flow {
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: page.d.areas
                            Rectangle {
                                id: chip
                                required property var modelData
                                width: inside.implicitWidth + 22
                                height: 32
                                radius: 16
                                color: Theme.field
                                Row {
                                    id: inside
                                    anchors.centerIn: parent
                                    spacing: 7
                                    Glyph { name: chip.modelData.icon; size: 15; color: Theme.accentText; anchors.verticalCenter: parent.verticalCenter }
                                    Label { text: chip.modelData.title; font.pixelSize: 13; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                                    Label { text: chip.modelData.count; muted: true; font.pixelSize: 12; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                                }
                            }
                        }
                    }
                    RowLayout {
                        visible: page.d.security > 0
                        spacing: 8
                        Glyph { name: "security-high-symbolic"; size: 16; color: Theme.ok }
                        Label { text: page.d.security === 1 ? qsTr("With 1 security update") : qsTr("With %1 security updates").arg(page.d.security); font.pixelSize: 13; Layout.fillWidth: true }
                    }
                    Push { visible: page.d.packages.length > 0; flat2: true; text: qsTr("Show every part"); glyph: "view-list-details-symbolic"; onClicked: list.open() }
                }
            }

            Card {
                title: qsTr("By itself")
                Entry {
                    title: qsTr("Search and load")
                    hint: page.d.days ? qsTr("In the background; it is installed when you restart") : qsTr("Only when you search yourself")
                    Pick {
                        name: qsTr("Search and load")
                        implicitWidth: 150
                        enabled: page.idle
                        at: page.d.days
                        choices: [1, 3, 7, 14, 30].concat([1, 3, 7, 14, 30, 0].includes(page.d.days) ? [] : [page.d.days]).map(n => ({ value: n, text: n === 1 ? qsTr("Every day") : qsTr("Every %1 days").arg(n) }))
                                .concat([{ value: 0, text: qsTr("Never") }])
                        onPicked: value => Updates.setDays(value)
                    }
                }
                Entry {
                    title: qsTr("Security updates every day")
                    hint: qsTr("Closes gaps at once, without a restart")
                    Toggle { name: qsTr("Security updates every day"); enabled: page.idle; on: page.d.daily; onSwitched: on => Updates.setDaily(on) }
                }
            }
        }
    }

    Card {
        visible: page.d.edition === 4
        Entry {
            icon: "edit-undo-symbolic"
            title: qsTr("Leave NovaOS 4 Beta")
            hint: qsTr("Back to NovaOS 3. Your files, apps and settings stay.")
            Push { text: qsTr("Go back …"); enabled: page.idle; onClicked: leave.open() }
        }
    }

    Sheet {
        id: ask
        title: qsTr("Get %1?").arg(page.d.card.name ?? "")
        icon: "system-software-update-symbolic"
        text: qsTr("It is loaded now and installed at the next restart. Your files and apps stay.")
        buttons: [
            Push { text: qsTr("Cancel"); onClicked: ask.close() },
            Push { main: true; text: qsTr("Load now"); onClicked: { ask.close(); Updates.getEdition() } }
        ]
    }
    Sheet {
        id: leave
        title: qsTr("Leave NovaOS 4 Beta?")
        icon: "edit-undo-symbolic"
        text: qsTr("NovaOS 3 comes back with its taskbar and its look, after a restart. Neo AI and the game go; your files, apps and settings stay. You can get NovaOS 4 Beta again at any time.")
        buttons: [
            Push { text: qsTr("Stay here"); onClicked: leave.close() },
            Push { bad: true; text: qsTr("Go back to NovaOS 3"); onClicked: { leave.close(); Updates.leave() } }
        ]
    }
    Sheet {
        id: list
        width: Math.min(640, parent.width - 40)
        title: qsTr("Every part of this update")
        ListView {
            id: parts
            Layout.fillWidth: true
            implicitHeight: Math.min(420, contentHeight)
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: page.d.packages
            delegate: Item {
                id: part
                required property var modelData
                width: ListView.view.width
                height: 48
                Glyph { x: 2; anchors.verticalCenter: parent.verticalCenter; name: part.modelData.security ? "security-high-symbolic" : "package-symbolic,package-x-generic-symbolic"; size: 18; color: part.modelData.security ? Theme.ok : Theme.muted }
                Column {
                    x: 32
                    width: parent.width - 32 - version.width - 16
                    anchors.verticalCenter: parent.verticalCenter
                    Label { width: parent.width; text: part.modelData.name; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: Font.Medium; font.pixelSize: 13 }
                    Label { width: parent.width; text: part.modelData.about ?? ""; elide: Text.ElideRight; wrapMode: Text.NoWrap; muted: true; font.pixelSize: 11 }
                }
                Label { id: version; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } width: Math.min(implicitWidth, 190); text: part.modelData.new; elide: Text.ElideRight; wrapMode: Text.NoWrap; muted: true; font.pixelSize: 11 }
            }
        }
        buttons: [ Push { text: qsTr("Close"); onClicked: list.close() } ]
    }
}
