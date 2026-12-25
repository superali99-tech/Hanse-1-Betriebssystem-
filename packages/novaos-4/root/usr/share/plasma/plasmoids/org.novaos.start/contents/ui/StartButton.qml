// In the taskbar: the start button and, next to it, the search field (can be hidden in the settings).
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

Item {
    id: bar

    required property var menu
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property int thick: vertical ? width : height
    readonly property bool field: !vertical && Plasmoid.configuration.showSearch
    readonly property int fieldWidth: Math.min(230, Math.max(150, Screen.width * 0.115))
    property bool wasExpanded: false

    Layout.minimumWidth: vertical ? 0 : thick + (field ? fieldWidth + 6 : 0)
    Layout.maximumWidth: vertical ? Infinity : Layout.minimumWidth
    Layout.minimumHeight: vertical ? thick : 0
    Layout.maximumHeight: vertical ? thick : Infinity

    // Plasma would draw a mark over the whole width; the button shows it itself
    readonly property var openLine: parent?.parent?.expandedFeedback ?? null
    Binding {
        target: bar.openLine
        property: "imagePath"
        value: ""
        when: bar.openLine !== null
    }

    component Tile: Rectangle {
        required property MouseArea area
        property bool on: false
        anchors.fill: parent
        anchors.margins: 1
        radius: 7
        color: Kirigami.Theme.textColor
        opacity: area.pressed ? 0.06 : on ? 0.13 : area.containsMouse ? 0.10 : 0
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    MouseArea {
        id: button
        width: bar.thick
        height: bar.thick
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: bar.menu.toolTipMainText
        Accessible.onPressAction: bar.menu.expanded = !bar.menu.expanded
        onPressed: bar.wasExpanded = bar.menu.expanded
        onClicked: {
            bar.menu.searchFirst = false;
            bar.menu.expanded = !bar.wasExpanded;
        }
        Keys.onPressed: event => {
            if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Select].includes(event.key)) {
                bar.menu.expanded = !bar.menu.expanded;
                event.accepted = true;
            }
        }
        Tile { area: button; on: bar.menu.expanded }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Math.round(Math.min(46, bar.thick * 0.92))
            height: width
            source: Plasmoid.icon
            roundToIconSize: false
            scale: button.pressed ? 0.84 : 1
            rotation: bar.menu.expanded ? 12 : 0
            Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
            Behavior on rotation { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
        }
    }

    MouseArea {
        id: search
        visible: bar.field
        anchors { left: button.right; leftMargin: 4; verticalCenter: parent.verticalCenter }
        width: bar.fieldWidth
        height: Math.min(34, bar.height - 4)
        hoverEnabled: true
        cursorShape: Qt.IBeamCursor
        Accessible.role: Accessible.Button
        Accessible.name: bar.menu.tr("Suche", "Search")
        onPressed: bar.wasExpanded = bar.menu.expanded
        onClicked: {
            bar.menu.searchFirst = true;
            bar.menu.expanded = !bar.wasExpanded;
        }
        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, search.containsMouse || (bar.menu.expanded && bar.menu.searchFirst) ? 0.13 : 0.08)
            border { width: 1; color: Qt.alpha(Kirigami.Theme.textColor, 0.12) }
            Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        }
        RowLayout {
            anchors { fill: parent; leftMargin: 12; rightMargin: 12 }
            spacing: 8
            Kirigami.Icon {
                implicitWidth: 16
                implicitHeight: 16
                source: "search-symbolic"
                isMask: true
                color: Kirigami.Theme.textColor
                opacity: 0.8
            }
            PC3.Label {
                Layout.fillWidth: true
                text: bar.menu.tr("Suche", "Search")
                elide: Text.ElideRight
                opacity: 0.72
            }
        }
    }
}
