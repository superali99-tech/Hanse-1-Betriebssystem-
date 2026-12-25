import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import Nova
import ".."

Page {
    title: qsTr("Account")
    Component.onCompleted: Account.refresh()

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 136
        radius: 16
        color: Theme.card
        border.width: 1
        border.color: Theme.line
        RowLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 20
            Avatar { size: 88 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Label { text: Account.data.name; font.pixelSize: 22; font.weight: Font.Bold; Layout.fillWidth: true; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                Label { muted: true; text: (Account.data.admin ? qsTr("Administrator") : qsTr("User")) + "  ·  " + Account.data.login; Layout.fillWidth: true }
                RowLayout {
                    Layout.topMargin: 8
                    spacing: 8
                    Push { text: qsTr("Change picture"); enabled: Account.data.path !== ""; onClicked: file.open() }
                    Push { text: qsTr("Change name"); enabled: Account.data.path !== ""; onClicked: { name.text = Account.data.name; rename.open(); name.selectAll(); name.forceActiveFocus() } }
                }
            }
        }
    }
    Card {
        title: qsTr("Sign in")
        Entry { icon: "password-show-on-symbolic"; title: qsTr("Password"); hint: qsTr("Change it, other users of this PC"); link: true; onClicked: System.open("systemsettings", ["kcm_users"]) }
        Entry { icon: "lock-symbolic,object-locked-symbolic"; title: qsTr("Lock the screen"); hint: qsTr("When NovaOS asks for the password"); link: true; onClicked: window.open("privacy") }
    }
    Card {
        title: qsTr("E-mail address")
        note: qsTr("It stays on this PC. NovaOS sends it nowhere.")
        Entry {
            icon: "internet-mail-symbolic"
            title: Account.data.mail !== "" ? Account.data.mail : qsTr("No e-mail address yet")
            hint: Account.data.mail === "" ? "" : Account.data.mailOk ? qsTr("Confirmed") : qsTr("Not confirmed yet")
            Push { text: Account.data.mail === "" ? qsTr("Add") : Account.data.mailOk ? qsTr("Change") : qsTr("Confirm"); onClicked: System.open("nova-account", ["--add-email"]) }
        }
    }
    Timer { interval: 3000; running: true; repeat: true; onTriggered: Account.refresh() }

    FileDialog { id: file; title: qsTr("Choose a picture"); nameFilters: [qsTr("Pictures") + " (*.jpg *.jpeg *.png *.webp *.avif)"]; onAccepted: Account.setPicture(decodeURIComponent(selectedFile.toString())) }
    Sheet {
        id: rename
        title: qsTr("Change name")
        icon: "user-symbolic"
        text: qsTr("The new name is on the login screen and in the start menu.")
        Field { id: name; Layout.fillWidth: true; maximumLength: 80; onAccepted: ok.clicked() }
        buttons: [ Push { text: qsTr("Cancel"); onClicked: rename.close() }, Push { id: ok; text: qsTr("Save"); main: true; enabled: name.text.trim() !== ""; onClicked: { rename.close(); Account.setName(name.text) } } ]
    }
}
