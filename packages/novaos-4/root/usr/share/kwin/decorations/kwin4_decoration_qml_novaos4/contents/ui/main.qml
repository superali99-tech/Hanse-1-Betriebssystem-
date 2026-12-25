// Window frame of NovaOS 4: the title on the left with the icon of the app, wide buttons up to the edge on
// the right (close gets red), round corners at the top, a soft shadow. Colours come from the colour scheme.
import QtQuick
import org.kde.kwin.decoration

Decoration {
    id: root

    readonly property var client: decoration.client
    readonly property bool maximized: client.maximized
    readonly property bool active: client.active
    readonly property int bar: Math.max(32, Math.round(title.implicitHeight) + 14)
    readonly property int corner: maximized || client.shaded ? 0 : 10
    readonly property int buttonWidth: Math.round(bar * 1.38)
    // KWin 6.3 keeps the title colours of its start when the colour scheme changes; its general palette follows
    // at once. When the two disagree about light or dark, the colours of NovaOS 4 are used.
    readonly property bool dark: system.window.hslLightness < 0.5
    readonly property bool old: dark !== options.titleBarColor.hslLightness < 0.5
    readonly property color paper: old ? (dark ? "#16181d" : "#eceff5") : options.titleBarColor
    readonly property color ink: old ? (dark ? "#f3f4f8" : "#1b1e25") : options.fontColor
    readonly property int space: 34      // of the shadow, as in the pictures
    property int calm: 0                 // no animation while the window appears

    alpha: true

    DecorationOptions {
        id: options
        deco: decoration
    }

    SystemPalette {
        id: system
    }

    BorderImage {
        anchors.fill: parent
        visible: !root.maximized
        source: root.active ? "shadow-active.png" : "shadow-inactive.png"
        border { left: 44; right: 44; top: 44; bottom: 44 }
    }

    Item {
        id: win
        anchors {
            fill: parent
            leftMargin: root.maximized ? 0 : root.padding.left
            rightMargin: root.maximized ? 0 : root.padding.right
            topMargin: root.maximized ? 0 : root.padding.top
            bottomMargin: root.maximized ? 0 : root.padding.bottom
        }

        // the thin line around the window
        Rectangle {
            anchors.fill: parent
            visible: !root.maximized
            topLeftRadius: root.corner
            topRightRadius: root.corner
            color: root.dark ? "#3a3d46" : "#b9bfca"
        }
        Rectangle {
            id: titleBar
            x: root.maximized ? 0 : 1
            y: root.maximized ? 0 : 1
            width: parent.width - 2 * x
            height: (root.maximized ? root.maximizedBorders.top : root.borders.top) - y
            topLeftRadius: Math.max(0, root.corner - 1)
            topRightRadius: Math.max(0, root.corner - 1)
            color: root.paper
            Behavior on color { ColorAnimation { duration: root.calm } }

            Component.onCompleted: decoration.installTitleItem(titleBar)

            ButtonGroup {
                id: leftButtons
                height: parent.height
                spacing: 0
                explicitSpacer: 8
                menuButton: menuPart
                appMenuButton: appMenuPart
                minimizeButton: minimizePart
                maximizeButton: maximizePart
                keepBelowButton: belowPart
                keepAboveButton: abovePart
                helpButton: helpPart
                shadeButton: shadePart
                allDesktopsButton: stickyPart
                closeButton: closePart
                buttons: options.titleButtonsLeft
                anchors.left: parent.left
            }
            Text {
                id: title
                anchors {
                    left: leftButtons.right
                    leftMargin: leftButtons.width > 0 ? 2 : 12
                    right: rightButtons.left
                    rightMargin: 12
                    verticalCenter: parent.verticalCenter
                }
                text: root.client.caption
                textFormat: Text.PlainText
                font: options.titleFont
                color: root.ink
                opacity: root.active ? 1 : 0.62
                elide: Text.ElideRight
                renderType: Text.NativeRendering
            }
            ButtonGroup {
                id: rightButtons
                height: parent.height
                spacing: 0
                explicitSpacer: 8
                menuButton: menuPart
                appMenuButton: appMenuPart
                minimizeButton: minimizePart
                maximizeButton: maximizePart
                keepBelowButton: belowPart
                keepAboveButton: abovePart
                helpButton: helpPart
                shadeButton: shadePart
                allDesktopsButton: stickyPart
                closeButton: closePart
                buttons: options.titleButtonsRight
                anchors.right: parent.right
            }
        }
    }

    component Part: TitleButton {
        frame: root
        ink: root.ink
        width: root.buttonWidth
        height: titleBar.height
        edge: Math.max(0, root.corner - 1)
    }
    Component { id: closePart; Part { buttonType: DecorationOptions.DecorationButtonClose } }
    Component { id: maximizePart; Part { objectName: "maximizeButton"; buttonType: DecorationOptions.DecorationButtonMaximizeRestore } }
    Component { id: minimizePart; Part { buttonType: DecorationOptions.DecorationButtonMinimize } }
    Component { id: helpPart; Part { buttonType: DecorationOptions.DecorationButtonQuickHelp; visible: root.client.providesContextHelp } }
    Component { id: appMenuPart; Part { buttonType: DecorationOptions.DecorationButtonApplicationMenu; visible: root.client.hasApplicationMenu } }
    Component { id: abovePart; Part { buttonType: DecorationOptions.DecorationButtonKeepAbove } }
    Component { id: belowPart; Part { buttonType: DecorationOptions.DecorationButtonKeepBelow } }
    Component { id: shadePart; Part { buttonType: DecorationOptions.DecorationButtonShade } }
    Component { id: stickyPart; Part { buttonType: DecorationOptions.DecorationButtonOnAllDesktops } }
    Component {
        id: menuPart
        Item {
            width: 34
            height: titleBar.height
            MenuButton {
                anchors.centerIn: parent
                anchors.horizontalCenterOffset: 1
                width: 18
                height: 18
            }
        }
    }

    Component.onCompleted: {
        borders.setBorders(1);
        borders.setTitle(root.bar);
        maximizedBorders.setTitle(root.bar - 2);
        extendedBorders.setAllBorders(6);
        padding.left = space;
        padding.right = space;
        padding.top = space;
        padding.bottom = space;
        calm = 120;
    }
    onBarChanged: {
        borders.setTitle(bar);
        maximizedBorders.setTitle(bar - 2);
    }
}
