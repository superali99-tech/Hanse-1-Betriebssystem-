import QtQuick
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Neo AI")
    Component.onCompleted: Neo.refresh()
    onVisibleChanged: if (visible) Neo.refresh()

    Card {
        Entry {
            icon: "nova-neo"
            title: qsTr("Neo AI")
            hint: qsTr("Answers questions, writes texts and does things on this PC")
            Push { main: true; text: qsTr("Open"); onClicked: System.open("nova-neo") }
        }
    }

    Card {
        title: qsTr("Model")
        note: qsTr("Neo thinks on this PC: what you write stays here, and it works without internet. Only a new model is loaded from the internet, once.")
        Repeater {
            model: Neo.data.models
            Entry {
                required property var modelData
                icon: "nova-neo-symbolic"
                title: modelData.name
                hint: modelData.text
                Label { visible: Neo.data.chosen === modelData.id; text: qsTr("In use"); color: Theme.accentText }
                Push { visible: Neo.data.chosen !== modelData.id; text: qsTr("Use"); onClicked: Neo.choose(modelData.id) }
            }
        }
        Entry {
            icon: "folder-download-symbolic"
            title: Neo.data.models.length ? qsTr("Load or delete models") : qsTr("Choose a model and load it")
            hint: Neo.data.models.length ? qsTr("The models on this PC take %1").arg(Neo.data.room) : qsTr("Neo needs one to answer.")
            link: true
            onClicked: System.open("nova-neo", ["--models"])
        }
    }
}
