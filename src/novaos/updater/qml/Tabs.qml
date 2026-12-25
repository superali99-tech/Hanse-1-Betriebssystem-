// The pages of the window, with the number of updates behind the name.
import QtQuick
import QtQuick.Templates as T
import Nova

Rectangle {
    id: root
    property var tabs: []
    property string here
    signal chosen(string id)
    implicitWidth: row.implicitWidth + 8
    implicitHeight: 42
    width: implicitWidth
    height: implicitHeight
    radius: 21
    color: Theme.field
    Rectangle {
        id: mark
        readonly property Item over: { for (let i = 0; i < repeater.count; i++) if (root.tabs[i].id === root.here) return repeater.itemAt(i); return null }
        x: over ? over.x + 4 : 4
        y: 4
        width: over ? over.width : 0
        height: 34
        radius: 17
        color: Theme.dark ? Theme.press : Theme.card
        border.width: 1
        border.color: Theme.line
        Behavior on x { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
        Behavior on width { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
    }
    Row {
        id: row
        x: 4
        y: 4
        Repeater {
            id: repeater
            model: root.tabs
            T.AbstractButton {
                id: tab
                required property var modelData
                readonly property bool on: modelData.id === root.here
                implicitWidth: words.implicitWidth + 36
                implicitHeight: 34
                hoverEnabled: true
                Accessible.name: modelData.title
                Accessible.role: Accessible.PageTab
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                onClicked: root.chosen(modelData.id)
                background: Rectangle { radius: 17; color: "transparent"; border.width: tab.visualFocus ? 2 : 0; border.color: Theme.accent }
                contentItem: Item {
                    Row {
                        id: words
                        anchors.centerIn: parent
                        spacing: 7
                        Label { text: tab.modelData.title; font.weight: tab.on ? Font.DemiBold : Font.Medium; muted: !tab.on && !tab.hovered; anchors.verticalCenter: parent.verticalCenter }
                        Rectangle {
                            visible: tab.modelData.count > 0
                            anchors.verticalCenter: parent.verticalCenter
                            width: Math.max(18, number.implicitWidth + 10)
                            height: 18
                            radius: 9
                            color: Theme.accent
                            Text { id: number; anchors.centerIn: parent; text: tab.modelData.count; color: Theme.onAccent; font.pixelSize: 11; font.weight: Font.Bold }
                        }
                    }
                }
            }
        }
    }
}
