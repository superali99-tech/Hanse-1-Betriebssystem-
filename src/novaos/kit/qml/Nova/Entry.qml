// One line of a card: sign, title, explanation and what can be done with it at the right (or below: "under").
import QtQuick
import QtQuick.Layouts

Item {
    id: root
    property string icon
    property var tint: null                     // a colour: the sign gets a coloured square
    property alias leading: lead.data           // something else in front
    property string title
    property string hint
    property bool rich: false
    property bool link: false                   // leads to another page
    property bool warn: false
    property bool off: false
    property alias under: below.data
    default property alias content: right.data
    signal clicked()

    Layout.fillWidth: true
    implicitHeight: Math.max(58, line.implicitHeight + 20) + (below.children.length ? below.implicitHeight + 14 : 0)
    enabled: !off
    opacity: off ? 0.5 : 1
    activeFocusOnTab: link
    Accessible.role: link ? Accessible.Button : Accessible.StaticText
    Accessible.name: title
    Accessible.description: hint
    Accessible.onPressAction: if (link) clicked()
    Keys.onReturnPressed: if (link) clicked()
    Keys.onSpacePressed: if (link) clicked()

    readonly property bool first: parent && parent.children.length > 0 && parent.children[0] === root

    Rectangle {
        anchors.fill: parent
        anchors.margins: 4
        radius: 11
        color: area.pressed ? Theme.press : Theme.hover
        visible: root.link && (area.containsMouse || root.activeFocus)
        border.width: root.activeFocus ? 2 : 0
        border.color: Theme.accent
    }
    Rectangle {
        visible: !root.first
        x: line.x
        width: parent.width - 2 * line.x
        height: 1
        color: Theme.line
    }
    MouseArea {
        id: area
        anchors.fill: parent
        enabled: root.link
        hoverEnabled: true
        cursorShape: root.link ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.clicked()
    }
    RowLayout {
        id: line
        x: 16
        width: parent.width - 32
        height: Math.max(58, implicitHeight + 20)
        spacing: 14
        Tile { visible: root.icon !== "" && root.tint !== null; name: root.icon; tint: root.tint ?? Theme.accent; Layout.alignment: Qt.AlignVCenter }
        Glyph { visible: root.icon !== "" && root.tint === null; name: root.icon; size: 22; color: Theme.text; Layout.alignment: Qt.AlignVCenter }
        RowLayout { id: lead; visible: children.length > 0; Layout.alignment: Qt.AlignVCenter }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            Label { text: root.title; font.weight: Font.Medium; Layout.fillWidth: true; maximumLineCount: 2; elide: Text.ElideRight }
            Label {
                visible: text !== ""
                text: root.hint
                textFormat: root.rich ? Text.StyledText : Text.PlainText
                muted: !root.warn
                color: root.warn ? Theme.warn : Theme.muted
                font.pixelSize: 12
                Layout.fillWidth: true
            }
        }
        RowLayout { id: right; spacing: 10; Layout.alignment: Qt.AlignVCenter | Qt.AlignRight }
        Glyph { visible: root.link; name: "go-next-symbolic"; size: 16; color: Theme.muted; Layout.alignment: Qt.AlignVCenter }
    }
    ColumnLayout {
        id: below
        x: 16
        y: line.height
        width: parent.width - 32
        visible: children.length > 0
    }
}
