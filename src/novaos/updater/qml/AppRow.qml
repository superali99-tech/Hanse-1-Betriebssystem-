// One app with an update: its picture with the progress around it, what is new, one button.
import QtQuick
import QtQuick.Layouts
import Nova

Rectangle {
    id: root
    required property var modelData
    readonly property var job: AppUpdates.jobs[modelData.id] ?? ({})
    readonly property string at: job.state ?? ""
    property bool wide: false
    property real full: 0                       // how high all of the text is, and folded up
    property real folded: 0
    readonly property bool tall: full > 40
    implicitHeight: body.implicitHeight + 34
    radius: 18
    color: Theme.card
    border.width: 1
    border.color: at === "run" ? Theme.accent : Theme.line
    Behavior on border.color { ColorAnimation { duration: 160 } }

    RowLayout {
        id: body
        x: 18
        y: 17
        width: parent.width - 36
        spacing: 16
        Item {
            implicitWidth: 64
            implicitHeight: 64
            Layout.alignment: Qt.AlignTop
            Ring { anchors.fill: parent; thick: 4; visible: root.at === "run" || root.at === "wait"; turning: root.at === "run" && (root.job.percent ?? 0) < 1; value: (root.job.percent ?? 0) / 100 }
            Glyph {
                anchors.centerIn: parent
                size: root.at === "run" || root.at === "wait" ? 36 : 52
                visible: root.modelData.id !== "blocks"
                name: [root.modelData.icon, root.modelData.theme, "application-x-executable"].filter(n => n).join(",")
                Behavior on size { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
            }
            Tile { visible: root.modelData.id === "blocks"; anchors.centerIn: parent; scale: root.at === "run" || root.at === "wait" ? 1 : 1.35; name: "package-symbolic"; tint: "#64748b" }
        }
        ColumnLayout {
            spacing: 3
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            Label { text: root.modelData.title; font.pixelSize: 16; font.weight: Font.DemiBold; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
            Label {
                Layout.fillWidth: true
                visible: text !== ""
                muted: true
                font.pixelSize: 12
                text: root.at === "run" ? (root.job.text || qsTr("Starting …")) : root.at === "wait" ? qsTr("Waiting for its turn")
                    : [root.modelData.old && root.modelData.new ? root.modelData.old + "  →  " + root.modelData.new : root.modelData.new || root.modelData.old, root.modelData.date,
                       root.modelData.size ? qsTr("up to %1").arg(root.modelData.size) : "", root.modelData.refs.length > 1 ? qsTr("%1 parts").arg(root.modelData.refs.length) : ""].filter(t => t).join("  ·  ")
            }
            Label { visible: root.at === "failed"; color: Theme.bad; font.pixelSize: 12; text: root.job.text ?? ""; Layout.fillWidth: true }
            Item {
                visible: root.modelData.news !== ""
                Layout.fillWidth: true
                Layout.topMargin: 5
                implicitHeight: root.wide || !root.tall ? root.full : root.folded
                clip: true
                Behavior on implicitHeight { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
                Text {
                    id: words
                    width: parent.width
                    onContentHeightChanged: height => root.full = height
                    text: root.modelData.news
                    textFormat: Text.RichText
                    wrapMode: Text.WordWrap
                    color: Theme.text
                    opacity: root.wide || !root.tall ? 0.86 : 0
                    Behavior on opacity { NumberAnimation { duration: 140 } }
                    font.pixelSize: 13
                }
                Text {     // folded up: the points in at most two lines
                    id: few
                    width: parent.width
                    onContentHeightChanged: height => root.folded = height
                    visible: root.tall && !root.wide
                    text: root.modelData.short || root.modelData.news
                    textFormat: root.modelData.short ? Text.PlainText : Text.StyledText
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    color: Theme.text
                    opacity: 0.86
                    font.pixelSize: 13
                }
            }
            Label {
                visible: root.tall && root.modelData.news !== ""
                text: root.wide ? qsTr("Show less") : qsTr("What is new")
                color: Theme.accentText
                font.pixelSize: 12
                font.weight: Font.DemiBold
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: text
                Accessible.onPressAction: root.wide = !root.wide
                Keys.onSpacePressed: root.wide = !root.wide
                Keys.onReturnPressed: root.wide = !root.wide
                font.underline: activeFocus
                MouseArea { anchors.fill: parent; anchors.margins: -5; cursorShape: Qt.PointingHandCursor; onClicked: root.wide = !root.wide }
            }
        }
        RowLayout {
            Layout.alignment: Qt.AlignTop
            Layout.topMargin: 13
            Push { visible: root.at === "" || root.at === "failed"; text: root.at === "failed" ? qsTr("Try again") : qsTr("Update"); onClicked: AppUpdates.update(root.modelData.id) }
            Push { visible: root.at === "wait"; flat2: true; text: qsTr("Leave out"); onClicked: AppUpdates.forget(root.modelData.id) }
            Label { visible: root.at === "run"; text: qsTr("%1 percent").arg(root.job.percent ?? 0); color: Theme.accentText; font.weight: Font.DemiBold; wrapMode: Text.NoWrap }
            Push { visible: root.at === "done" && root.modelData.id !== "blocks"; glyph: "checkmark-symbolic"; text: qsTr("Open"); onClicked: AppUpdates.open(root.modelData.id) }
        }
    }
}
