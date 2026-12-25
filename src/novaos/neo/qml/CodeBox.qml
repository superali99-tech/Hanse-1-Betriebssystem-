// A piece of code with its own box and a button to copy it.
import QtQuick
import QtQuick.Templates as T
import Nova

Rectangle {
    id: root
    property string code
    property string lang
    implicitHeight: head.height + Math.min(420, words.implicitHeight) + 24
    radius: 12
    color: Theme.dark ? Qt.darker(Theme.paper, 1.35) : Qt.tint(Theme.card, Qt.alpha(Theme.text, 0.045))
    border.width: 1
    border.color: Theme.line
    Item {
        id: head
        width: parent.width
        height: 36
        Label { x: 14; anchors.verticalCenter: parent.verticalCenter; text: root.lang || qsTr("Code"); muted: true; font.pixelSize: 12 }
        Round { size: 30; anchors { right: parent.right; rightMargin: 5; verticalCenter: parent.verticalCenter } glyph: "edit-copy-symbolic"; tip: qsTr("Copy"); onClicked: System.copy(root.code) }
    }
    Flickable {
        id: area
        x: 14
        y: head.height + 4
        width: parent.width - 28
        height: Math.min(420, words.implicitHeight) + 12
        contentWidth: words.implicitWidth
        contentHeight: words.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: contentWidth > width || contentHeight > height
        TextEdit {
            id: words
            text: root.code
            textFormat: TextEdit.PlainText
            readOnly: true
            selectByMouse: true
            color: Theme.text
            selectionColor: Theme.accent
            selectedTextColor: Theme.onAccent
            font.family: "monospace"
            font.pixelSize: 13
        }
        T.ScrollBar.horizontal: T.ScrollBar { height: 8; visible: area.contentWidth > area.width; contentItem: Rectangle { radius: 3; color: Theme.text; opacity: 0.25 } }
        T.ScrollBar.vertical: T.ScrollBar { width: 8; visible: area.contentHeight > area.height + 14; contentItem: Rectangle { radius: 3; color: Theme.text; opacity: 0.25 } }
    }
}
