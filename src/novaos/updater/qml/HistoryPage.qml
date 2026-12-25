import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: page
    widest: 760
    readonly property var entries: Log.data.entries

    Label { visible: Log.data.ready && page.entries.length === 0; muted: true; text: qsTr("Nothing has been updated yet."); Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; Layout.topMargin: 60 }

    ColumnLayout {
        spacing: 0
        Layout.fillWidth: true
        Repeater {
            model: page.entries
            Item {
                id: item
                required property var modelData
                required property int index
                readonly property bool newDay: index === 0 || page.entries[index - 1].day !== modelData.day
                readonly property bool last: index === page.entries.length - 1
                Layout.fillWidth: true
                implicitHeight: (newDay ? 46 : 0) + surface.height + 10
                Label { visible: item.newDay; x: 44; y: 14; text: item.modelData.day; strong: true; muted: true; font.pixelSize: 13 }
                Rectangle { x: 15; y: item.index === 0 ? surface.y + surface.height / 2 : 0; width: 2; height: (item.last ? surface.y + surface.height / 2 : item.height) - y; color: Theme.line }
                Rectangle {
                    x: 16 - width / 2
                    anchors.verticalCenter: surface.verticalCenter
                    width: item.modelData.big ? 20 : 12
                    height: width
                    radius: width / 2
                    color: item.modelData.failed ? Theme.bad : item.modelData.app !== "" ? Theme.faint : Theme.accent
                    border.width: 3
                    border.color: Theme.paper
                }
                Rectangle {
                    id: surface
                    x: 42
                    y: item.newDay ? 46 : 0
                    width: parent.width - 42
                    height: Math.max(54, what.implicitHeight + 22)
                    radius: 14
                    color: item.modelData.big ? Theme.accentSoft : Theme.card
                    border.width: 1
                    border.color: item.modelData.big ? Theme.accent : Theme.line
                    RowLayout {
                        anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
                        spacing: 12
                        Glyph { visible: item.modelData.app !== ""; name: item.modelData.app + "," + (item.modelData.app === "browser" ? "nova-browser," : "") + "application-x-executable"; size: 28 }
                        ColumnLayout {
                            id: what
                            spacing: 1
                            Layout.fillWidth: true
                            Label { text: item.modelData.title; font.weight: Font.DemiBold; Layout.fillWidth: true }
                            Label { visible: text !== ""; text: item.modelData.text; muted: !item.modelData.failed; color: item.modelData.failed ? Theme.bad : Theme.muted; font.pixelSize: 12; Layout.fillWidth: true }
                        }
                        Label { text: item.modelData.clock; muted: true; font.pixelSize: 12 }
                    }
                }
            }
        }
    }
}
