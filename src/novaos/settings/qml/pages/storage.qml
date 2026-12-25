import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Storage")
    parentTitle: qsTr("System")
    Component.onCompleted: Storage.refresh()
    readonly property var main: Storage.data.disks.find(d => d.path === "/") ?? ({ name: "", text: "", share: 0, total: 1, full: false })

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: body.implicitHeight + 44
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        ColumnLayout {
            id: body
            x: 22
            y: 22
            width: parent.width - 44
            spacing: 14
            RowLayout {
                Label { text: root.main.name; font.pixelSize: 18; font.weight: Font.Bold; Layout.fillWidth: true }
                Label { text: root.main.text; muted: !root.main.full; color: root.main.full ? Theme.warn : Theme.muted }
            }
            Meter {
                Layout.fillWidth: true
                implicitHeight: 14
                parts: Storage.data.weighed ? Storage.data.kinds.map(k => ({ share: k.size / root.main.total, color: k.color })) : [{ share: root.main.share, color: Theme.accent }]
            }
            RowLayout {
                visible: !Storage.data.weighed
                spacing: 10
                Spinner { size: 16; color: Theme.accent }
                Label { text: qsTr("Adding up what takes up space …"); muted: true }
            }
            Grid {
                visible: Storage.data.weighed
                Layout.fillWidth: true
                columns: width > 560 ? 2 : 1
                columnSpacing: 30
                rowSpacing: 10
                Repeater {
                    model: Storage.data.kinds
                    RowLayout {
                        required property var modelData
                        width: (parent.width - (parent.columns - 1) * 30) / parent.columns
                        spacing: 10
                        Rectangle { width: 10; height: 10; radius: 5; color: modelData.color }
                        Label { text: modelData.title; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                        Label { text: modelData.text; muted: true }
                    }
                }
            }
        }
    }
    Card {
        title: qsTr("Tidy up")
        Entry { icon: "user-trash-symbolic"; title: qsTr("Trash"); hint: Storage.data.trash; Push { text: qsTr("Empty"); bad: true; enabled: Storage.data.trashSize > 0; onClicked: ask.open() } }
        Entry { icon: "folder-images-symbolic"; title: qsTr("Preview pictures"); hint: Storage.data.thumbs + (Storage.data.weighed ? " – " + qsTr("they are made again when they are needed") : ""); Push { text: qsTr("Delete"); enabled: Storage.data.thumbsSize > 0; onClicked: Storage.clearThumbs() } }
        Entry { icon: "drive-harddisk-symbolic"; title: qsTr("Nova Disk"); hint: qsTr("Find large files and get deleted ones back"); link: true; onClicked: System.open("nova-disk") }
    }
    Card {
        visible: Storage.data.disks.length > 1
        title: qsTr("Other disks")
        Repeater {
            model: Storage.data.disks.filter(d => d.path !== "/")
            Entry {
                required property var modelData
                icon: "drive-removable-media-usb-symbolic"
                title: modelData.name
                hint: modelData.text
                Meter { value: modelData.share; implicitWidth: 180 }
                Push { text: qsTr("Open"); onClicked: System.open("xdg-open", [modelData.path]) }
            }
        }
    }
    Sheet {
        id: ask
        title: qsTr("Empty the trash?")
        icon: "user-trash-symbolic"
        tint: Theme.bad
        text: qsTr("%1 are deleted for good. This cannot be undone.").arg(Storage.data.trash)
        buttons: [
            Push { text: qsTr("Cancel"); onClicked: ask.close() },
            Push { text: qsTr("Empty the trash"); bad: true; onClicked: { ask.close(); Storage.emptyTrash() } }
        ]
    }
}
