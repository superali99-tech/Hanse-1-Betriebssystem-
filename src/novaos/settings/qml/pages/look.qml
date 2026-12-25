import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import Nova

Page {
    id: root
    title: qsTr("Personalisation")
    Component.onCompleted: Look.refresh()

    // light or dark, as two small desktops
    RowLayout {
        spacing: 16
        Repeater {
            model: [{ dark: false, text: qsTr("Light") }, { dark: true, text: qsTr("Dark") }]
            Rectangle {
                id: choice
                required property var modelData
                readonly property bool on: Look.data.dark === modelData.dark
                Layout.fillWidth: true
                Layout.maximumWidth: 330
                implicitHeight: 178
                radius: 16
                color: Theme.card
                border.width: on ? 2 : 1
                border.color: on || activeFocus ? Theme.accent : Theme.line
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.text
                Accessible.checked: on
                Keys.onSpacePressed: Look.setDark(modelData.dark)
                Rectangle {
                    x: 10
                    y: 10
                    width: parent.width - 20
                    height: 120
                    radius: 9
                    clip: true
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: choice.modelData.dark ? "#0a1230" : "#bcd3ff" }
                        GradientStop { position: 1; color: choice.modelData.dark ? "#1d4fb8" : "#7fa9ff" }
                    }
                    Rectangle {
                        x: parent.width * 0.2
                        y: 16
                        width: parent.width * 0.6
                        height: 74
                        radius: 7
                        color: choice.modelData.dark ? "#1c1e24" : "#ffffff"
                        Column { x: 10; y: 12; spacing: 7
                            Rectangle { width: 64; height: 7; radius: 3; color: choice.modelData.dark ? "#f3f4f8" : "#1b1e25" }
                            Rectangle { width: 96; height: 5; radius: 2; color: choice.modelData.dark ? "#555b69" : "#c6ccd8" }
                            Rectangle { width: 80; height: 5; radius: 2; color: choice.modelData.dark ? "#555b69" : "#c6ccd8" }
                            Rectangle { width: 40; height: 13; radius: 5; color: Look.data.accent }
                        }
                    }
                    Rectangle {
                        anchors.bottom: parent.bottom
                        width: parent.width
                        height: 15
                        color: choice.modelData.dark ? "#e616181d" : "#e6f3f5f9"
                        Row { anchors.centerIn: parent; spacing: 5; Repeater { model: 5; Rectangle { width: 8; height: 8; radius: 2; color: index === 0 ? Look.data.accent : choice.modelData.dark ? "#555b69" : "#b2bac9" } } }
                    }
                }
                Label { x: 16; y: 142; text: choice.modelData.text; strong: true }
                Rectangle { visible: choice.on; x: parent.width - 34; y: 142; width: 20; height: 20; radius: 10; color: Theme.accent; Glyph { anchors.centerIn: parent; name: "checkmark-symbolic,dialog-ok-apply-symbolic"; size: 14; color: Theme.onAccent } }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (!choice.on) Look.setDark(choice.modelData.dark) }
            }
        }
        Item { Layout.fillWidth: true }
    }

    Card {
        title: qsTr("Accent colour")
        pad: 16
        Flow {
            Layout.fillWidth: true
            spacing: 12
            Repeater {
                model: Look.data.accents
                Rectangle {
                    id: dot
                    required property var modelData
                    readonly property bool on: Look.data.accent === modelData.value
                    width: 38
                    height: 38
                    radius: 19
                    color: "transparent"
                    border.width: on || activeFocus ? 2 : 0
                    border.color: on ? modelData.value : Theme.text
                    activeFocusOnTab: true
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.text
                    Accessible.checked: on
                    Keys.onSpacePressed: Look.setAccent(modelData.value)
                    Rectangle {
                        anchors.centerIn: parent
                        width: dot.on ? 28 : area.containsMouse ? 34 : 31
                        height: width
                        radius: width / 2
                        color: dot.modelData.value
                        Behavior on width { NumberAnimation { duration: 110 } }
                        Glyph { visible: dot.on; anchors.centerIn: parent; name: "checkmark-symbolic,dialog-ok-apply-symbolic"; size: 16; color: "#ffffff" }
                    }
                    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Look.setAccent(dot.modelData.value) }
                }
            }
        }
    }

    Card {
        title: qsTr("Wallpaper")
        note: qsTr("The lock screen shows the same picture.")
        pad: 14
        GridLayout {
            id: grid
            Layout.fillWidth: true
            columns: Math.max(2, Math.floor(width / 196))
            columnSpacing: 12
            rowSpacing: 12
            Repeater {
                model: Look.data.wallpapers
                Item {
                    id: paper
                    required property var modelData
                    readonly property bool on: Look.data.wallpaper === modelData.path
                    Layout.fillWidth: true
                    implicitHeight: width * 0.5625 + 24
                    activeFocusOnTab: true
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: modelData.name
                    Accessible.checked: on
                    Keys.onSpacePressed: Look.setWallpaper(modelData.path)
                    Rectangle { width: parent.width; height: parent.height - 24; radius: 11; color: Theme.field }
                    Picture { width: parent.width; height: parent.height - 24; radius: 11; path: paper.modelData.preview }
                    Rectangle { width: parent.width; height: parent.height - 24; radius: 11; color: "transparent"; border.width: paper.on ? 3 : over.containsMouse || paper.activeFocus ? 2 : 0; border.color: paper.on ? Theme.accent : Theme.faint }
                    Label { y: parent.height - 18; width: parent.width; text: paper.modelData.name; font.pixelSize: 12; muted: !paper.on; strong: paper.on; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                    MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Look.setWallpaper(paper.modelData.path) }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                implicitHeight: width * 0.5625
                radius: 11
                color: own.containsMouse ? Theme.hover : "transparent"
                border.width: activeFocus ? 2 : 1
                border.color: activeFocus ? Theme.accent : Theme.faint
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: qsTr("Choose your own picture")
                Keys.onSpacePressed: file.open()
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 16
                    spacing: 6
                    Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: "list-add-symbolic"; size: 22; color: Theme.muted }
                    Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: qsTr("Your own picture"); font.pixelSize: 12; muted: true }
                }
                MouseArea { id: own; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: file.open() }
            }
        }
    }

    Card {
        title: qsTr("Taskbar")
        Entry {
            title: qsTr("Start and apps")
            Segments { at: Look.data.centered; choices: [{ value: false, text: qsTr("Left") }, { value: true, text: qsTr("Centre") }]; onPicked: v => Look.setCentered(v) }
        }
        Entry { title: qsTr("Make room for windows"); hint: qsTr("The taskbar goes away when a window needs the space"); Toggle { on: Look.data.hiding; name: qsTr("Make room for windows"); onSwitched: on => Look.setHiding(on) } }
        Entry { title: qsTr("Translucent"); hint: qsTr("The wallpaper shines through"); Toggle { on: Look.data.seeThrough; name: qsTr("Translucent"); onSwitched: on => Look.setSeeThrough(on) } }
        Entry { title: qsTr("Something is missing?"); hint: qsTr("Puts the taskbar back to how it was at the beginning"); Push { text: qsTr("Repair the taskbar"); onClicked: fix.open() } }
    }
    Card {
        title: qsTr("More")
        Entry { title: qsTr("Blur behind menus"); hint: qsTr("Off: a little faster on old computers"); Toggle { on: Look.data.blur; name: qsTr("Blur behind menus"); onSwitched: on => Look.setBlur(on) } }
        Entry { icon: "view-list-icons-symbolic"; title: qsTr("Icons, fonts, window frames"); hint: qsTr("All designs of the desktop"); link: true; onClicked: System.open("systemsettings", ["kcm_lookandfeel"]) }
    }

    FileDialog {
        id: file
        title: qsTr("Choose a picture")
        nameFilters: [qsTr("Pictures") + " (*.jpg *.jpeg *.png *.webp *.avif *.jxl)"]
        onAccepted: Look.setWallpaper(decodeURIComponent(selectedFile.toString()))
    }
    Sheet {
        id: fix
        title: qsTr("Repair the taskbar?")
        icon: "tools-symbolic,configure"
        text: qsTr("It is made new. Pinned apps stay, what you have added to the taskbar yourself goes away.")
        buttons: [ Push { text: qsTr("Cancel"); onClicked: fix.close() }, Push { text: qsTr("Repair"); main: true; onClicked: { fix.close(); Look.repairTaskbar() } } ]
    }
}
