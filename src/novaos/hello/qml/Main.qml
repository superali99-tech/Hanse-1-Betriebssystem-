// Welcome to NovaOS 4: hello, the look, Neo, and where everything is.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import Nova

Window {
    id: window
    width: 940
    height: 660
    minimumWidth: 700
    minimumHeight: 600
    visible: true
    color: Theme.paper
    title: qsTr("Welcome to NovaOS 4")

    property int at: 0
    readonly property int last: 3
    function go(where) { at = Math.max(0, Math.min(last, where)) }
    onClosing: Hello.done()
    Component.onCompleted: { Hello.refresh(); Look.refresh() }
    Shortcut { sequences: ["Ctrl+W", StandardKey.Cancel]; onActivated: window.close() }
    Shortcut { sequence: "Right"; onActivated: window.go(window.at + 1) }
    Shortcut { sequence: "Left"; onActivated: window.go(window.at - 1) }

    Item {
        id: pages
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: foot.top }
        clip: true

        Leaf {
            number: 0
            at: window.at
            Picture {
                id: art
                x: 20
                y: 20
                width: parent.width - 40
                height: parent.height - 226
                radius: 18
                path: "/usr/share/wallpapers/NovaQuasar/contents/images_dark/3840x2160.jpg"
                Rectangle {
                    x: 22
                    y: 22
                    width: tag.implicitWidth + 28
                    height: 30
                    radius: 15
                    color: "#99000000"
                    Label { id: tag; anchors.centerIn: parent; text: "NovaOS 4 Beta  ·  „Quasar“"; color: "white"; font.pixelSize: 13 }
                }
            }
            Column {
                anchors { top: art.bottom; topMargin: 26; horizontalCenter: parent.horizontalCenter }
                width: Math.min(680, parent.width - 60)
                spacing: 10
                Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: qsTr("Hello %1, everything is new").arg(Hello.data.name); strong: true; font.pixelSize: 32; elide: Text.ElideRight }
                Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.pixelSize: 15; text: qsTr("Taskbar and start menu, settings, updates, Neo AI and a game of its own. Your files and apps are still where they were.") }
                Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; muted: true; text: qsTr("This is a beta: something may still go wrong. The way back to NovaOS 3 is in NovaOS Update.") }
            }
        }

        Leaf {
            number: 1
            at: window.at
            Column {
                anchors.centerIn: parent
                width: Math.min(620, parent.width - 60)
                spacing: 22
                Column {
                    width: parent.width
                    spacing: 6
                    Label { width: parent.width; text: qsTr("How should it look?"); strong: true; font.pixelSize: 30 }
                    Label { width: parent.width; wrapMode: Text.WordWrap; muted: true; text: qsTr("You see it at once. You can change it at any time in Settings › Personalisation.") }
                }
                RowLayout {
                    width: parent.width
                    spacing: 16
                    Shade { Layout.fillWidth: true; dark: false; text: qsTr("Light") }
                    Shade { Layout.fillWidth: true; dark: true; text: qsTr("Dark") }
                }
                RowLayout {
                    width: parent.width
                    Label { Layout.fillWidth: true; text: qsTr("Colour"); strong: true }
                    Row {
                        spacing: 10
                        Repeater {
                            model: Look.data.accents
                            Rectangle {
                                id: dot
                                required property var modelData
                                readonly property bool on: Look.data.accent === modelData.value
                                width: 34
                                height: 34
                                radius: 17
                                color: "transparent"
                                border.width: on || activeFocus ? 2 : 0
                                border.color: Theme.text
                                activeFocusOnTab: true
                                Accessible.role: Accessible.RadioButton
                                Accessible.name: modelData.text
                                Accessible.checked: on
                                Keys.onSpacePressed: Look.setAccent(modelData.value)
                                Rectangle { anchors.centerIn: parent; width: 26; height: 26; radius: 13; color: dot.modelData.value }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Look.setAccent(dot.modelData.value) }
                            }
                        }
                    }
                }
                RowLayout {
                    width: parent.width
                    Label { Layout.fillWidth: true; text: qsTr("Start button"); strong: true }
                    Segments {
                        choices: [{ value: false, text: qsTr("Left") }, { value: true, text: qsTr("Centre") }]
                        at: Look.data.centered
                        onPicked: value => Look.setCentered(value)
                    }
                }
            }
        }

        Leaf {
            number: 2
            at: window.at
            Column {
                anchors.centerIn: parent
                width: Math.min(620, parent.width - 60)
                spacing: 18
                Glyph { anchors.horizontalCenter: parent.horizontalCenter; name: "nova-neo"; size: 104 }
                Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: qsTr("Neo AI is built in"); strong: true; font.pixelSize: 30 }
                Label { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; font.pixelSize: 15; text: qsTr("Neo answers questions, writes texts and does things on your PC. It runs on this PC: no internet needed, nothing leaves it. Load a model once, then it works.") }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    spacing: 10
                    Repeater {
                        model: [qsTr("“Night light on”"), qsTr("“Timer 10 minutes”"), qsTr("“How does a rainbow form?”")]
                        Rectangle {
                            required property string modelData
                            width: words.implicitWidth + 30
                            height: 38
                            radius: 19
                            color: Theme.card
                            border.color: Theme.line
                            Label { id: words; anchors.centerIn: parent; text: parent.modelData }
                        }
                    }
                }
                Push {
                    anchors.horizontalCenter: parent.horizontalCenter
                    main: true
                    glyph: Hello.data.model ? "" : "folder-download-symbolic"
                    text: Hello.data.model ? qsTr("Open Neo") : qsTr("Choose a model and load it")
                    onClicked: System.open("nova-neo", Hello.data.model ? [] : ["--models"])
                }
                Label { visible: !Hello.data.model; width: parent.width; horizontalAlignment: Text.AlignHCenter; muted: true; text: qsTr("You can also do that later. It loads in the background.") }
            }
        }

        Leaf {
            number: 3
            at: window.at
            Column {
                anchors.centerIn: parent
                width: Math.min(820, parent.width - 48)
                spacing: 20
                Label { width: parent.width; text: qsTr("That is where everything is"); strong: true; font.pixelSize: 30 }
                GridLayout {
                    width: parent.width
                    columns: 2
                    rowSpacing: 14
                    columnSpacing: 14
                    Tip { icon: "start-here-novaos4"; title: qsTr("Start menu"); text: qsTr("Press the Windows key and just type: apps, files, settings, sums.") }
                    Tip { icon: "preferences-system"; title: qsTr("Quick switches"); text: qsTr("Windows key + A: WLAN, Bluetooth, volume, brightness.") }
                    Tip { icon: "nova-settings"; title: qsTr("Settings"); text: qsTr("Everything in one window, with search."); action: qsTr("Open"); onOpened: System.open("nova-settings") }
                    Tip { visible: Hello.data.game; icon: "nova-perseid"; title: "PERSEID: STERNENFALL"; text: qsTr("The game of NovaOS."); action: qsTr("Play now"); onOpened: System.open("nova-perseid") }
                }
                Label { width: parent.width; wrapMode: Text.WordWrap; muted: true; text: qsTr("Something does not work? Write down what you did, or take a photo of the screen. That helps to repair it.") }
            }
        }
    }

    Item {
        id: foot
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 74
        Rectangle { width: parent.width; height: 1; color: Theme.line }
        Row {
            anchors { left: parent.left; leftMargin: 26; verticalCenter: parent.verticalCenter }
            spacing: 8
            Repeater {
                model: window.last + 1
                Rectangle {
                    width: index === window.at ? 24 : 8
                    height: 8
                    radius: 4
                    color: index === window.at ? Theme.accent : Theme.faint
                    Behavior on width { NumberAnimation { duration: 180 } }
                    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: window.go(index) }
                }
            }
        }
        Row {
            anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter }
            spacing: 10
            Push { visible: window.at > 0; text: qsTr("Back"); onClicked: window.go(window.at - 1) }
            Push { main: true; focus: true; text: window.at === window.last ? qsTr("Let's go") : qsTr("Next"); onClicked: window.at === window.last ? window.close() : window.go(window.at + 1) }
        }
    }
    Toast { id: toast }
    Connections { target: System; function onToast(text) { toast.show(text) } }
}
