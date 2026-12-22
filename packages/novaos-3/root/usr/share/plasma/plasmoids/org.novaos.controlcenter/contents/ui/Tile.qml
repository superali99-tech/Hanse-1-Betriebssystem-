// A large tile: a click switches, the arrow on the right opens the page with the details.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

NovaButton {
    id: tile

    property string iconName
    property string subtitle
    property bool busy: false
    property string moreText         // what the arrow does; empty: no arrow
    readonly property color ink: on ? "white" : Kirigami.Theme.textColor
    signal opened

    implicitWidth: 160
    implicitHeight: 64
    Layout.fillWidth: true
    leftPadding: 12
    rightPadding: moreText !== "" ? 4 : 12
    Accessible.checkable: true
    Accessible.checked: on
    Accessible.description: subtitle
    Keys.onRightPressed: event => {
        if (moreText !== "") {
            opened();
        } else {
            event.accepted = false;
        }
    }

    background: Glass {
        radius: 22
        on: tile.on
        hovered: tile.hovered
        pressed: tile.pressed
        focused: tile.visualFocus
    }
    contentItem: RowLayout {
        spacing: 10

        Rectangle {
            implicitWidth: 38
            implicitHeight: 38
            radius: 19
            color: Qt.alpha(tile.ink, tile.on ? 0.22 : 0.09)
            Kirigami.Icon {
                anchors.centerIn: parent
                width: 20
                height: 20
                source: tile.iconName
                isMask: true
                color: tile.ink
                visible: !tile.busy
            }
            PlasmaComponents.BusyIndicator {
                anchors.centerIn: parent
                width: 24
                height: 24
                running: tile.busy
                visible: running
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: tile.text
                color: tile.ink
                elide: Text.ElideRight
                font.weight: Font.DemiBold
                textFormat: Text.PlainText
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: tile.subtitle
                visible: text !== ""
                color: tile.ink
                opacity: tile.on ? 0.9 : 0.7
                elide: Text.ElideRight
                font: Kirigami.Theme.smallFont
                textFormat: Text.PlainText
            }
        }
        RoundButton {
            visible: tile.moreText !== ""
            implicitWidth: 34
            implicitHeight: 34
            flat: true
            focusPolicy: Qt.NoFocus   // keyboard: arrow right on the tile
            iconName: "go-next-symbolic"
            iconSize: 16
            ink: tile.ink
            text: tile.moreText
            onClicked: tile.opened()
        }
    }
}
