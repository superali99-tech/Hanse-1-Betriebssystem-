// One button of the title bar. The symbols are drawn here: always sharp, in the colour of the title.
import QtQuick
import QtQuick.Shapes
import org.kde.kwin.decoration

DecorationButton {
    id: button

    required property Item frame
    required property color ink
    property int edge: 0                 // radius in the corner of the window
    readonly property bool isClose: buttonType === DecorationOptions.DecorationButtonClose
    readonly property color line: isClose && (hovered || pressed) ? "white" : ink
    readonly property real strength: enabled ? (frame.active || hovered ? 1 : 0.55) : 0.30

    Rectangle {
        anchors.fill: parent
        topRightRadius: button.isClose ? button.edge : 0
        color: button.isClose ? (button.pressed ? "#b3242f" : "#e23644") : button.ink
        opacity: !button.enabled ? 0 : button.isClose ? (button.hovered || button.pressed ? 1 : 0)
                                                      : button.pressed ? 0.18 : button.hovered ? 0.10 : button.toggled ? 0.08 : 0
        Behavior on opacity { NumberAnimation { duration: 110 } }
    }

    Item {
        id: sign
        anchors.centerIn: parent
        width: 11
        height: 11
        opacity: button.strength

        // minimize
        Rectangle {
            visible: button.buttonType === DecorationOptions.DecorationButtonMinimize
            y: 5; width: 11; height: 1
            color: button.line
        }
        // maximize - restore
        Rectangle {
            readonly property bool back: button.frame.maximized
            visible: button.buttonType === DecorationOptions.DecorationButtonMaximizeRestore
            x: 0; y: back ? 2 : 0
            width: back ? 9 : 11; height: width
            radius: 2
            color: "transparent"
            border { width: 1; color: button.line }
        }
        Shape {
            visible: button.buttonType === DecorationOptions.DecorationButtonMaximizeRestore && button.frame.maximized
            anchors.fill: parent
            ShapePath {
                strokeWidth: 1; strokeColor: button.line; fillColor: "transparent"
                PathSvg { path: "M2.5,0.5 H8.5 A2,2 0 0 1 10.5,2.5 V8.5" }
            }
        }
        // close
        Shape {
            visible: button.isClose
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 1.15; strokeColor: button.line; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                PathSvg { path: "M0.8,0.8 L10.2,10.2 M10.2,0.8 L0.8,10.2" }
            }
        }
        // the seldom ones as letters and arrows
        Text {
            anchors.centerIn: parent
            visible: text !== ""
            color: button.line
            font.pixelSize: 13
            text: ({ [DecorationOptions.DecorationButtonQuickHelp]: "?",
                     [DecorationOptions.DecorationButtonApplicationMenu]: "≡",
                     [DecorationOptions.DecorationButtonKeepAbove]: "▴",
                     [DecorationOptions.DecorationButtonKeepBelow]: "▾",
                     [DecorationOptions.DecorationButtonShade]: "–",
                     [DecorationOptions.DecorationButtonOnAllDesktops]: "●" })[button.buttonType] ?? ""
        }
    }
}
