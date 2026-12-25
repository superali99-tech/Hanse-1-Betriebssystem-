import QtQuick
import QtQuick.Layouts
import Nova

Page {
    title: qsTr("About this PC")
    parentTitle: qsTr("System")
    Component.onCompleted: Device.refresh()

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 128
        radius: 16
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#0d1b3e" }
            GradientStop { position: 0.6; color: "#1a4fc4" }
            GradientStop { position: 1; color: "#5b8dff" }
        }
        RowLayout {
            anchors.fill: parent
            anchors.margins: 24
            spacing: 20
            Glyph { name: "novaos"; size: 68 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text { text: Device.data.edition; color: "#ffffff"; font.pixelSize: 23; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight }
                Text { text: qsTr("Version %1 · based on Debian 13").arg(Device.data.build); color: "#d6e2ff" }
            }
        }
    }
    Card {
        Entry {
            title: qsTr("Name of this PC")
            hint: qsTr("This is how other devices see it")
            Label { text: Device.data.host; muted: true }
            Push { text: qsTr("Rename"); onClicked: { name.text = Device.data.host; rename.open(); name.selectAll(); name.forceActiveFocus() } }
        }
        Entry { visible: Device.data.model !== ""; title: qsTr("Model"); Label { text: Device.data.model; muted: true } }
    }
    Card {
        title: qsTr("What is in it")
        Repeater {
            model: Device.data.facts
            Entry {
                required property var modelData
                title: modelData.title
                Label { text: modelData.text; muted: true; Layout.maximumWidth: 460; horizontalAlignment: Text.AlignRight }
            }
        }
    }
    Card {
        Entry { icon: "edit-copy-symbolic"; title: qsTr("Copy all this"); hint: qsTr("For somebody who helps you"); Push { text: qsTr("Copy"); onClicked: System.copy(Device.data.text) } }
        Entry { icon: "help-contents-symbolic"; title: qsTr("Help"); hint: qsTr("Instructions for NovaOS"); link: true; onClicked: System.open("nova-help") }
        Entry { icon: "speedometer-symbolic"; title: qsTr("Task manager"); hint: qsTr("What is running right now"); link: true; onClicked: System.open("nova-taskmanager") }
    }
    Sheet {
        id: rename
        title: qsTr("Rename this PC")
        icon: "computer-symbolic"
        text: qsTr("NovaOS asks for your password for this.")
        Field { id: name; Layout.fillWidth: true; maximumLength: 60; onAccepted: ok.clicked() }
        buttons: [
            Push { text: qsTr("Cancel"); onClicked: rename.close() },
            Push { id: ok; text: qsTr("Rename"); main: true; enabled: name.text.trim() !== ""; onClicked: { rename.close(); Device.setHost(name.text) } }
        ]
    }
}
