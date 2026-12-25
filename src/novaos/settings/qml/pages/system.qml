import QtQuick
import QtQuick.Layouts
import Nova

Page {
    title: qsTr("System")
    Component.onCompleted: { Device.refresh(); Look.refresh(); Power.refresh() }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 148
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 22
            Rectangle {     // the screen of this PC, small
                Layout.preferredWidth: 186
                Layout.preferredHeight: 112
                radius: 10
                color: "#0b0d11"
                Picture {
                    anchors.fill: parent
                    anchors.margins: 4
                    radius: 7
                    path: { const now = Look.data.wallpapers.find(w => w.path === Look.data.wallpaper); return now ? now.preview : "" }
                    Rectangle {
                        anchors.bottom: parent.bottom
                        width: parent.width
                        height: 11
                        bottomLeftRadius: 7
                        bottomRightRadius: 7
                        color: Theme.dark ? "#cc16181d" : "#ccf3f5f9"
                        Row { anchors.centerIn: parent; spacing: 3; Repeater { model: 5; Rectangle { width: 6; height: 6; radius: 2; color: index === 0 ? Theme.accent : Theme.faint } } }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Label { text: Device.data.host; font.pixelSize: 21; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                Label { text: Device.data.model; muted: true; visible: text !== ""; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                Label { text: Device.data.edition; muted: true; Layout.fillWidth: true }
                Push { text: qsTr("Rename"); Layout.topMargin: 8; onClicked: window.open("about") }
            }
        }
    }

    Card {
        Repeater {
            model: [
                ["display", qsTr("Size, brightness, night light, second screen")],
                ["sound", qsTr("Volume, loudspeaker, microphone, volume of each app")],
                ["notify", qsTr("Do not disturb, place and duration")],
                ["power", Power.data.battery.there ? Power.data.battery.percent + " % – " + Power.data.battery.text : qsTr("Energy mode, screen off, sleep mode")],
                ["storage", qsTr("What takes up space, empty the trash")],
                ["about", qsTr("Name, processor, memory, version")]
            ]
            Entry {
                required property var modelData
                readonly property var page: window.info(modelData[0])
                icon: page.icon
                tint: page.color
                title: page.title
                hint: modelData[1]
                link: true
                onClicked: window.open(modelData[0])
            }
        }
    }
    Card {
        Entry {
            icon: "configure"
            title: qsTr("All settings of the desktop")
            hint: qsTr("For experts: window rules, shortcuts, desktop effects and everything else")
            link: true
            onClicked: System.open("systemsettings")
        }
    }
}
