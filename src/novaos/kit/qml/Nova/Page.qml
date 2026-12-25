// One page: a big title (with the way back) and below it the cards, one under the other.
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

Flickable {
    id: root
    property string title
    property string hint
    property string parentTitle
    property alias extra: extra.data            // at the right of the title
    property int widest: 880
    readonly property bool headed: title !== ""
    default property alias content: column.data
    signal back()

    contentWidth: width
    contentHeight: column.implicitHeight + column.y + 30
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    clip: true
    focus: true
    Keys.onPressed: event => {
        const page = height * 0.85
        if (event.key === Qt.Key_PageDown) contentY = Math.min(Math.max(0, contentHeight - height), contentY + page)
        else if (event.key === Qt.Key_PageUp) contentY = Math.max(0, contentY - page)
        else return
        event.accepted = true
    }

    T.ScrollBar.vertical: T.ScrollBar {
        id: bar
        width: 12
        padding: 3
        policy: T.ScrollBar.AsNeeded
        visible: root.contentHeight > root.height + 1
        contentItem: Rectangle { radius: 3; color: Theme.text; opacity: bar.pressed ? 0.45 : bar.hovered ? 0.32 : 0.18 }
    }

    readonly property real side: Math.max(20, (width - widest) / 2)

    RowLayout {
        id: head
        visible: root.headed
        x: root.side
        y: 26
        width: root.width - 2 * root.side
        spacing: 8
        Round {
            visible: root.parentTitle !== ""
            glyph: "go-previous-symbolic"
            tip: root.parentTitle
            onClicked: root.back()
        }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            Label {
                text: root.title
                font.pixelSize: 27
                font.weight: Font.Bold
                font.letterSpacing: -0.4
                Layout.fillWidth: true
            }
            Label { text: root.hint; muted: true; visible: text !== ""; Layout.fillWidth: true }
        }
        RowLayout { id: extra; spacing: 8 }
    }

    ColumnLayout {
        id: column
        x: root.side
        y: root.headed ? head.y + head.height + 20 : 4
        width: root.width - 2 * root.side
        spacing: 16
    }
}
