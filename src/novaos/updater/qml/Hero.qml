// The state of the system at a glance: a ring on the night sky of NovaOS 4, one sentence, one button.
import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import Nova

Item {
    id: root
    property bool small: false
    readonly property var d: Updates.data
    readonly property var job: Updates.job
    readonly property string kind: job.kind && job.kind !== "set" ? job.kind : ""
    readonly property bool working: kind !== ""
    readonly property bool known: working && kind !== "search" && job.percent >= 0
    readonly property string look: !d.ready ? "search" : working ? kind : d.state
    readonly property bool wide: width > 700
    readonly property color glow: look === "fresh" ? "#3ddc97" : "#6aa8ff"
    implicitHeight: wide ? Math.max(292, words.implicitHeight + 64) : ring.height + words.implicitHeight + 88

    Rectangle { anchors.fill: parent; radius: 24; color: "#070b14" }
    Picture { anchors.right: parent.right; width: root.wide ? parent.width * 0.56 : parent.width; height: parent.height; radius: 24; path: Art.sky }
    Rectangle {
        anchors.fill: parent
        radius: 24
        gradient: Gradient {
            orientation: root.wide ? Gradient.Horizontal : Gradient.Vertical
            GradientStop { position: 0; color: root.wide ? "#070b14" : "#b3070b14" }
            GradientStop { position: 0.45; color: root.wide ? "#070b14" : "#a0070b14" }
            GradientStop { position: 0.75; color: root.wide ? "#59070b14" : "#d0070b14" }
            GradientStop { position: 1; color: root.wide ? "#1a070b14" : "#e6070b14" }
        }
        border.width: 1
        border.color: Qt.rgba(1, 1, 1, 0.08)
    }

    Item {
        id: ring
        width: root.wide ? 188 : 150
        height: width
        x: root.wide ? 44 : Math.round((parent.width - width) / 2)
        y: root.wide ? Math.round((parent.height - height) / 2) : 30
        Shape {      // a soft light behind the ring
            anchors.centerIn: parent
            width: parent.width * 1.7
            height: width
            opacity: 0.55
            ShapePath {
                strokeWidth: -1
                fillGradient: RadialGradient {
                    centerX: ring.width * 0.85; centerY: centerX; centerRadius: ring.width * 0.85; focalX: centerX; focalY: centerY
                    GradientStop { position: 0; color: Qt.alpha(root.glow, 0.5) }
                    GradientStop { position: 0.6; color: Qt.alpha(root.glow, 0.14) }
                    GradientStop { position: 1; color: Qt.alpha(root.glow, 0) }
                }
                PathAngleArc { centerX: ring.width * 0.85; centerY: centerX; radiusX: ring.width * 0.85; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
            }
        }
        Ring {
            anchors.fill: parent
            thick: 11
            track: Qt.rgba(1, 1, 1, 0.16)
            color: root.glow
            turning: root.look === "search" || root.working && !root.known
            value: root.known ? root.job.percent / 100 : root.look === "fresh" || root.look === "ready" || root.look === "restart" ? 1 : 0
        }
        Column {
            anchors.centerIn: parent
            spacing: -2
            Text {
                visible: root.known || root.look === "found"
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.known ? root.job.percent : root.d.count
                color: "white"
                font.pixelSize: 52
                font.weight: Font.Bold
                font.letterSpacing: -1.5
            }
            Text {
                visible: root.known || root.look === "found"
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.known ? qsTr("percent") : root.d.count === 1 ? qsTr("Update") : qsTr("Updates")
                color: Qt.rgba(1, 1, 1, 0.75)
                font.pixelSize: 14
                font.weight: Font.Medium
            }
        }
        Glyph {
            id: sign
            visible: !root.known && root.look !== "found"
            anchors.centerIn: parent
            size: 68
            color: "white"
            name: ({ fresh: "checkmark-symbolic", ready: "system-reboot-symbolic", restart: "system-reboot-symbolic" })[root.look]
                  ?? "system-software-update-symbolic"
            onNameChanged: pop.restart()
            NumberAnimation { id: pop; target: sign; property: "scale"; from: 0.6; to: 1; duration: 320; easing.type: Easing.OutBack }
        }
    }

    ColumnLayout {
        id: words
        x: root.wide ? ring.x + ring.width + 44 : 28
        y: root.wide ? Math.round((parent.height - height) / 2) : ring.y + ring.height + 26
        width: root.wide ? Math.min(parent.width - x - 40, 520) : parent.width - 56
        spacing: 8

        Rectangle {
            Layout.alignment: root.wide ? Qt.AlignLeft : Qt.AlignHCenter
            implicitWidth: Math.min(chip.implicitWidth + 26, words.width)
            implicitHeight: 27
            radius: 13.5
            color: Qt.rgba(1, 1, 1, 0.13)
            Text { id: chip; anchors.centerIn: parent; text: [root.d.name, root.d.code ? "„" + root.d.code + "“" : "", root.d.build].filter(t => t).join("  ·  "); color: Qt.rgba(1, 1, 1, 0.88); font.pixelSize: 12; font.weight: Font.Medium }
        }
        Text {
            Layout.fillWidth: true
            horizontalAlignment: root.wide ? Text.AlignLeft : Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: root.wide ? 30 : 25
            font.weight: Font.Bold
            font.letterSpacing: -0.5
            Accessible.role: Accessible.Heading
            text: {
                switch (root.look) {
                case "search": return qsTr("Searching for updates …")
                case "fresh": return qsTr("Everything is up to date")
                case "found": return root.d.restart ? qsTr("An update for NovaOS is here") : qsTr("Updates without a restart")
                case "load": return qsTr("The update is being loaded")
                case "install": return qsTr("Updates are being installed")
                case "edition": return qsTr("%1 is being loaded").arg(root.d.card.name ?? "NovaOS")
                case "leave": return qsTr("Going back …")
                case "ready": return root.d.title !== "" ? qsTr("%1 is ready").arg(root.d.title) : qsTr("The update is ready")
                case "restart": return qsTr("Done – please restart")
                case "live": return qsTr("You are trying out NovaOS")
                }
                return ""
            }
        }
        Text {
            Layout.fillWidth: true
            Layout.maximumWidth: 420
            Layout.alignment: root.wide ? Qt.AlignLeft : Qt.AlignHCenter
            horizontalAlignment: root.wide ? Text.AlignLeft : Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: Qt.rgba(1, 1, 1, 0.82)
            font.pixelSize: 14
            lineHeight: 1.15
            visible: text !== ""
            text: {
                switch (root.look) {
                case "fresh": return qsTr("Last search: %1").arg(root.d.checked) + (root.d.next !== "" ? "  ·  " + qsTr("next by itself: %1").arg(root.d.next) : "")
                case "found": return (root.d.sizeText !== "" ? qsTr("%1 to load.").arg(root.d.sizeText) + " " : "")
                        + (root.d.restart ? qsTr("You can go on working in the meantime. It is installed when you restart.") : qsTr("Installed at once, you can go on working."))
                case "ready": return root.d.title !== "" ? qsTr("It is installed at the next restart. Your files and apps stay. Please save your work first.")
                                                         : qsTr("It is installed at the next restart and takes a few minutes. Please save your work first.")
                case "restart": return qsTr("The updates are installed. NovaOS uses everything new after a restart.")
                case "live": return qsTr("Updates come as soon as NovaOS is installed on this PC.")
                case "search": return ""
                }
                return [root.job.text, root.job.left].filter(t => t).join("  ·  ")
            }
        }
        Text {
            visible: text !== "" && !root.working
            Layout.fillWidth: true
            Layout.maximumWidth: 420
            Layout.alignment: root.wide ? Qt.AlignLeft : Qt.AlignHCenter
            horizontalAlignment: root.wide ? Text.AlignLeft : Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#ffc46b"
            font.pixelSize: 13
            text: root.d.problem || (root.d.failed ? qsTr("Not everything could be installed at the last restart. Please try it once more.") : "")
        }
        Steps {
            visible: root.look === "load" || root.look === "ready" || root.look === "install" || root.look === "edition"
            Layout.fillWidth: true
            Layout.maximumWidth: 460
            Layout.alignment: root.wide ? Qt.AlignLeft : Qt.AlignHCenter
            Layout.topMargin: 6
            names: root.look === "install" ? [qsTr("Fetch"), qsTr("Install"), qsTr("Done")] : [qsTr("Fetch"), qsTr("Restart"), qsTr("Install")]
            at: root.look === "ready" ? 1 : root.look === "install" ? Math.max(0, root.job.percent) / 50 : Math.max(0, root.job.percent) / 100
        }
        Grid {     // next to each other, in a narrow window one below the other
            Layout.alignment: root.wide ? Qt.AlignLeft : Qt.AlignHCenter
            Layout.topMargin: 10
            columns: root.wide ? 3 : 1
            spacing: 10
            horizontalItemAlignment: Grid.AlignHCenter
            visible: !root.working && root.d.ready
            Push {
                main: true
                implicitHeight: 42
                visible: root.look === "fresh"
                glyph: "view-refresh-symbolic"
                text: qsTr("Search for updates")
                onClicked: { Updates.search(); AppUpdates.search() }
            }
            Push {
                main: true
                implicitHeight: 42
                visible: root.look === "found"
                glyph: "download-symbolic"
                text: root.d.restart ? qsTr("Load now") : qsTr("Install now")
                onClicked: Updates.load()
            }
            Push {
                main: true
                implicitHeight: 42
                visible: root.look === "ready" || root.look === "restart"
                glyph: "system-reboot-symbolic"
                text: root.look === "ready" ? qsTr("Restart and install") : qsTr("Restart now")
                onClicked: Updates.restart(false)
            }
            Push {
                glass: true
                implicitHeight: 42
                visible: root.look === "ready"
                glyph: "system-shutdown-symbolic"
                text: qsTr("Install and switch off")
                onClicked: Updates.restart(true)
            }
            Push {
                glass: true
                implicitHeight: 42
                visible: root.look === "found" || root.look === "fresh"
                text: qsTr("See all details")
                onClicked: Updates.more()
            }
        }
    }
}
