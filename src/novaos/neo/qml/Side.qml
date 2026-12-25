// The conversations so far.
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Nova

Rectangle {
    id: root
    property string page
    signal fresh()
    signal chosen(string id)
    signal models()
    color: Theme.side
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.line }

    component Wide: T.AbstractButton {
        id: wide
        property string glyph
        property bool on: false
        implicitHeight: 42
        hoverEnabled: true
        Accessible.name: text
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        background: Rectangle { radius: 12; color: wide.on ? Theme.accentSoft : wide.down ? Theme.press : wide.hovered ? Theme.hover : "transparent"; border.width: wide.visualFocus ? 2 : 0; border.color: Theme.accent }
        contentItem: Item {
            Glyph { x: 12; anchors.verticalCenter: parent.verticalCenter; name: wide.glyph; size: 18; color: Theme.text }
            Label { x: 42; width: parent.width - 52; anchors.verticalCenter: parent.verticalCenter; text: wide.text; font.weight: Font.Medium; elide: Text.ElideRight; wrapMode: Text.NoWrap }
        }
    }
    Wide { id: fresh; x: 12; y: 14; width: parent.width - 24; glyph: "document-edit-symbolic"; text: qsTr("New chat"); onClicked: root.fresh() }
    ListView {
        id: list
        x: 12
        width: parent.width - 24
        anchors { top: fresh.bottom; topMargin: 8; bottom: foot.top; bottomMargin: 8 }
        clip: true
        spacing: 1
        boundsBehavior: Flickable.StopAtBounds
        model: Talk.chats
        section.property: "modelData.group"
        section.delegate: Label { required property string section; text: section; muted: true; font.pixelSize: 12; font.weight: Font.DemiBold; leftPadding: 12; topPadding: 12; bottomPadding: 5 }
        delegate: T.AbstractButton {
            id: row
            required property var modelData
            width: ListView.view.width
            implicitHeight: 38
            hoverEnabled: true
            Accessible.name: modelData.title
            readonly property bool here: root.page === "talk" && modelData.id === Talk.here
            onClicked: root.chosen(modelData.id)
            background: Rectangle { radius: 11; color: row.here ? Theme.accentSoft : row.hovered || bin.hovered ? Theme.hover : "transparent"; border.width: row.visualFocus ? 2 : 0; border.color: Theme.accent }
            contentItem: Item { Label { x: 12; width: parent.width - 24 - (bin.visible ? 22 : 0); anchors.verticalCenter: parent.verticalCenter; text: row.modelData.title; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: row.here ? Font.DemiBold : Font.Normal } }
            Round { id: bin; visible: row.hovered || hovered || visualFocus; size: 30; anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } glyph: "edit-delete-symbolic"; tip: qsTr("Delete"); onClicked: { sheet.id = row.modelData.id; sheet.text = row.modelData.title; sheet.open() } }
        }
        T.ScrollBar.vertical: T.ScrollBar { width: 8; visible: list.contentHeight > list.height; contentItem: Rectangle { radius: 3; color: Theme.text; opacity: 0.2 } }
    }
    Label {
        visible: Talk.chats.length === 0
        anchors.centerIn: list
        width: list.width - 30
        horizontalAlignment: Text.AlignHCenter
        text: qsTr("Your conversations will be here. They stay on this PC.")
        muted: true
        font.pixelSize: 13
    }
    Wide { id: foot; x: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; width: parent.width - 24; glyph: "nova-neo-symbolic"; text: qsTr("Models"); on: root.page === "models"; onClicked: root.models() }
    Sheet {
        id: sheet
        property string id
        title: qsTr("Delete this conversation?")
        icon: "edit-delete-symbolic"
        tint: Theme.bad
        buttons: [Push { text: qsTr("Cancel"); onClicked: sheet.close() }, Push { text: qsTr("Delete"); bad: true; onClicked: { sheet.close(); Talk.remove(sheet.id) } }]
    }
}
