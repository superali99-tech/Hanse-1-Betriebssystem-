// One message: yours in a bubble at the right, Neo's as plain text; what NovaOS has done as a small card.
import QtQuick
import QtQuick.Layouts
import Nova

Item {
    id: root
    required property int index
    required property string said_role
    required property string said_text
    required property var said_blocks
    required property var said_files
    required property var said_order
    required property string said_thought
    required property string said_state
    required property string said_note
    property bool last: false
    readonly property bool mine: said_role === "you"
    readonly property bool ordered: !mine && (said_order.text ?? "") !== ""
    readonly property bool writes: said_state === "writes"
    property bool open: false
    implicitHeight: mine ? bubble.height + (chips.visible ? chips.height + 6 : 0) : answer.implicitHeight
    HoverHandler { id: over }

    // yours
    Flow {
        id: chips
        visible: root.mine && root.said_files.length > 0
        anchors.right: parent.right
        width: Math.min(implicitWidth, parent.width * 0.78)
        layoutDirection: Qt.RightToLeft
        spacing: 6
        Repeater {
            model: root.said_files
            Rectangle {
                required property string modelData
                width: chip.implicitWidth + 22; height: 28; radius: 9; color: Theme.field
                Row { id: chip; anchors.centerIn: parent; spacing: 6
                    Glyph { name: "text-x-generic-symbolic"; size: 14; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
                    Label { text: modelData; font.pixelSize: 12; elide: Text.ElideMiddle; width: Math.min(implicitWidth, 200); wrapMode: Text.NoWrap } }
            }
        }
    }
    Rectangle {
        id: bubble
        visible: root.mine
        anchors.right: parent.right
        y: chips.visible ? chips.height + 6 : 0
        width: Math.min(measure.implicitWidth + 34, root.width * 0.78)
        height: mineText.height + 22
        radius: 18
        color: Theme.accentSoft
        Text { id: measure; visible: false; text: root.mine ? root.said_text : ""; font: mineText.font }
        TextEdit {
            id: mineText
            x: 17; y: 11
            width: parent.width - 34
            text: root.mine ? root.said_text : ""
            textFormat: TextEdit.PlainText
            wrapMode: TextEdit.Wrap
            readOnly: true
            selectByMouse: true
            color: Theme.text
            selectionColor: Theme.accent
            selectedTextColor: Theme.onAccent
            font.pixelSize: 15
        }
    }

    // Neo
    RowLayout {
        id: answer
        visible: !root.mine
        width: parent.width
        spacing: 14
        Star { size: 28; busy: root.writes; Layout.alignment: Qt.AlignTop; Layout.topMargin: root.ordered ? 11 : 0 }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 10

            // what NovaOS has done
            Rectangle {
                visible: root.ordered
                Layout.fillWidth: true
                Layout.maximumWidth: 560
                Layout.alignment: Qt.AlignLeft
                implicitHeight: Math.max(52, orderRow.implicitHeight + 24)
                radius: 14
                color: Theme.card
                border.width: 1
                border.color: Theme.line
                RowLayout {
                    id: orderRow
                    anchors { left: parent.left; right: parent.right; leftMargin: 14; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    spacing: 12
                    Glyph { name: root.said_order.icon ?? ""; size: 22; color: /-symbolic$/.test(name) ? (root.said_order.good === false ? Theme.warn : Theme.accentText) : null }
                    Label { text: root.said_order.text ?? ""; font.pixelSize: 15; lineHeight: 1.2; Layout.fillWidth: true }
                    Push { visible: text !== ""; text: root.said_order.button ?? ""; main: true; onClicked: Talk.press(root.index) }
                }
            }

            // what it thought before
            Label {
                visible: root.said_thought !== ""
                text: (root.writes && root.said_text === "" ? qsTr("Neo is thinking …") : qsTr("What Neo thought")) + (root.open ? "  ▾" : "  ▸")
                muted: true
                font.pixelSize: 13
                Layout.topMargin: 5
                TapHandler { onTapped: root.open = !root.open }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
            Rectangle {
                visible: root.open && root.said_thought !== ""
                Layout.fillWidth: true
                implicitHeight: thought.implicitHeight + 4
                color: "transparent"
                Rectangle { width: 3; height: parent.height; radius: 2; color: Theme.line }
                Label { id: thought; x: 16; y: 2; width: parent.width - 16; text: root.said_thought.trim(); muted: true; font.pixelSize: 13; lineHeight: 1.2 }
            }
            Label {
                visible: root.writes && root.said_text === "" && root.said_thought === ""
                text: Talk.state === "wake" ? qsTr("%1 is waking up …").arg(Talk.modelName) : qsTr("Neo is reading …")
                muted: true
                font.pixelSize: 15
                Layout.topMargin: 4
            }

            Repeater {
                model: root.said_blocks.length
                delegate: Loader {
                    id: piece
                    required property int index
                    readonly property var block: root.said_blocks[index] ?? ({ kind: "text", text: "", lang: "" })
                    Layout.fillWidth: true
                    Layout.topMargin: index === 0 ? 3 : 0
                    sourceComponent: block.kind === "code" ? code : words
                    Component {
                        id: words
                        TextEdit {
                            text: piece.block.text
                            textFormat: TextEdit.MarkdownText
                            wrapMode: TextEdit.Wrap
                            readOnly: true
                            selectByMouse: true
                            color: Theme.text
                            selectionColor: Theme.accent
                            selectedTextColor: Theme.onAccent
                            font.pixelSize: 15
                            onLinkActivated: link => { if (/^https?:/.test(link)) Qt.openUrlExternally(link) }
                            HoverHandler { cursorShape: parent.hoveredLink !== "" ? Qt.PointingHandCursor : Qt.IBeamCursor }
                        }
                    }
                    Component { id: code; CodeBox { code: piece.block.text; lang: piece.block.lang } }
                }
            }
            Label {
                visible: root.said_note !== ""
                text: root.said_note
                color: root.said_state === "failed" ? Theme.warn : Theme.muted
                font.pixelSize: 13
                Layout.fillWidth: true
            }
            Row {
                visible: !root.writes && !root.ordered && !root.mine
                opacity: over.hovered || root.last ? 1 : 0
                spacing: 2
                Layout.leftMargin: -7
                Layout.topMargin: -4
                Behavior on opacity { NumberAnimation { duration: 100 } }
                Round { size: 32; visible: root.said_text !== ""; glyph: "edit-copy-symbolic"; tip: qsTr("Copy"); onClicked: System.copy(root.said_text) }
                Round { size: 32; visible: root.last && Talk.model !== ""; glyph: "view-refresh-symbolic"; tip: qsTr("Answer again"); onClicked: Talk.again() }
            }
        }
    }
}
