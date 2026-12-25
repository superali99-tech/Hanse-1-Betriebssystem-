// One out of a list: choices = [{ value, text }], "at" is the value that is set.
import QtQuick
import QtQuick.Templates as T

T.ComboBox {
    id: root
    property var choices: []
    property var at
    property string name
    signal picked(var value)
    model: choices
    textRole: "text"
    valueRole: "value"
    readonly property int place: { for (let i = 0; i < choices.length; i++) if (choices[i].value === at) return i; return -1 }
    currentIndex: place
    onActivated: index => { const value = choices[index].value; currentIndex = Qt.binding(() => root.place); if (value !== at) picked(value) }
    implicitWidth: Math.min(320, Math.max(150, longest.width + 56))
    implicitHeight: 36
    hoverEnabled: true
    Accessible.name: name
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    TextMetrics {
        id: longest
        font: root.font
        text: root.choices.reduce((a, c) => c.text.length > a.length ? c.text : a, "")
    }
    background: Rectangle {
        radius: 10
        color: root.hovered || root.popup.visible ? Qt.tint(Theme.field, Qt.alpha(Theme.text, 0.05)) : Theme.field
        border.width: root.visualFocus ? 2 : 1
        border.color: root.visualFocus ? Theme.accent : Theme.line
        opacity: root.enabled ? 1 : 0.5
    }
    contentItem: Text {
        leftPadding: 14
        rightPadding: 34
        text: root.currentIndex < 0 ? "–" : root.displayText
        color: Theme.text
        opacity: root.enabled ? 1 : 0.5
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    indicator: Glyph { x: root.width - 28; anchors.verticalCenter: parent.verticalCenter; name: "go-down-symbolic"; size: 14; color: Theme.muted }
    delegate: T.ItemDelegate {
        id: item
        required property var modelData
        required property int index
        width: ListView.view.width
        height: 36
        hoverEnabled: true
        highlighted: root.highlightedIndex === index
        background: Rectangle { radius: 8; color: item.highlighted || item.hovered ? Theme.hover : "transparent" }
        contentItem: Item {
            Rectangle { visible: root.currentIndex === item.index; width: 3; height: 16; radius: 2; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter; x: 2 }
            Text {
                x: 14
                width: parent.width - 20
                height: parent.height
                text: item.modelData.text
                color: Theme.text
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
                font.weight: root.currentIndex === item.index ? Font.DemiBold : Font.Normal
            }
        }
    }
    popup: T.Popup {
        y: root.height + 4
        width: Math.max(root.width, 180)
        implicitHeight: Math.min(340, list.contentHeight + 12)
        margins: 8
        padding: 6
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 90 } }
        exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 70 } }
        background: Rectangle { radius: 12; color: Theme.card; border.width: 1; border.color: Theme.line }
        contentItem: ListView {
            id: list
            clip: true
            model: root.popup.visible ? root.delegateModel : null
            currentIndex: root.highlightedIndex
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: T.ScrollBar {
                id: bar
                width: 8
                visible: list.contentHeight > list.height
                contentItem: Rectangle { radius: 3; color: Theme.text; opacity: 0.25 }
            }
        }
    }
}
