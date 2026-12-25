// The start menu: search at the top, pinned apps (drag to arrange), all apps, files used last, and at the
// bottom the person, the settings and the power button.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.coreaddons as KCoreAddons
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.plasmoid

FocusScope {
    id: page

    required property var menu
    property string view: "home"                       // or "apps"
    property bool powerOpen: false
    property bool updateReady: false                   // an update waits for the restart
    readonly property bool searching: search.text !== ""
    readonly property int cols: 6
    readonly property int cell: 104
    readonly property int free: Screen.height - 150
    readonly property int pinnedRows: free < 600 ? 2 : 3
    readonly property int recentRows: free < 520 ? 1 : free < 690 ? 2 : 3

    Layout.preferredWidth: cols * cell + 24
    Layout.minimumWidth: Layout.preferredWidth
    Layout.maximumWidth: Layout.preferredWidth
    Layout.preferredHeight: Math.min(free, 52 + 44 + pinnedRows * 94 + 52 + recentRows * 54 + 74)
    Layout.minimumHeight: Layout.preferredHeight
    Layout.maximumHeight: Layout.preferredHeight
    focus: true

    function reset() {
        powerOpen = false;
        view = "home";
        pinned.currentIndex = -1;
        pinned.positionViewAtBeginning();
        search.clear();
        search.forceActiveFocus();
        updateCheck.run("test -e /var/lib/novaos/updates/prepared && echo yes || echo no");
    }
    function start(model, index) {
        if (model?.trigger(index, "", null)) {
            menu.close();
        }
    }
    function key(event) {                              // arrows go into the visible list, letters into the search
        const list = searching ? found : view === "apps" ? allList : pinned;
        if (event.key === Qt.Key_Escape) {
            if (powerOpen) {
                powerOpen = false;
            } else if (searching) {
                search.clear();
            } else if (view !== "home") {
                view = "home";
            } else {
                menu.close();
            }
        } else if ([Qt.Key_Down, Qt.Key_Up, Qt.Key_Left, Qt.Key_Right].includes(event.key)) {
            const grid = list === pinned;
            if (!grid && (event.key === Qt.Key_Left || event.key === Qt.Key_Right)) {
                return;
            }
            const step = event.key === Qt.Key_Right ? 1 : event.key === Qt.Key_Left ? -1 : event.key === Qt.Key_Down ? (grid ? cols : 1) : (grid ? -cols : -1);
            list.currentIndex = list.currentIndex < 0 ? 0 : Math.max(0, Math.min(list.count - 1, list.currentIndex + step));
        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            if (list.count > 0 && list.currentIndex >= 0) {
                start(list.model, list.currentIndex);
            } else if (searching && found.count === 0) {
                askNeo();
            }
        } else {
            return;
        }
        event.accepted = true;
    }
    function askNeo() {
        const text = search.text.replace(/[^\p{L}\p{N} .,;:!?+*%()\/=-]/gu, " ");
        menu.run("nova-neo --ask '" + text + "'");
    }

    Connections {
        target: page.menu
        function onExpandedChanged() {
            if (page.menu.expanded) {
                page.reset();
            }
        }
    }
    Component.onCompleted: reset()
    Keys.onPressed: event => key(event)
    Binding { target: page.menu; property: "query"; value: search.text }
    Command {
        id: updateCheck
        onAnswer: text => page.updateReady = text === "yes"
    }
    KCoreAddons.KUser { id: person }

    // ---------------------------------------------------------------- parts
    component Glow: Rectangle {
        property bool hovered: false
        property bool chosen: false
        property bool pressed: false
        anchors.fill: parent
        radius: 9
        color: chosen ? Kirigami.Theme.highlightColor : Kirigami.Theme.textColor
        opacity: chosen ? (hovered ? 0.34 : 0.26) : pressed ? 0.06 : hovered ? 0.10 : 0
        Behavior on opacity { NumberAnimation { duration: 90 } }
    }
    component Title: PC3.Label {
        font.weight: Font.DemiBold
        font.pixelSize: 14
        elide: Text.ElideRight
    }
    component Chip: PC3.AbstractButton {               // small button with a text and an arrow
        id: chip
        property string sign: ""
        property bool back: false
        implicitWidth: row.implicitWidth + 22
        implicitHeight: 28
        hoverEnabled: true
        Accessible.name: text
        background: Rectangle {
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, chip.pressed ? 0.07 : chip.hovered || chip.visualFocus ? 0.17 : 0.10)
            Behavior on color { ColorAnimation { duration: 90 } }
        }
        contentItem: Item {
            RowLayout {
                id: row
                anchors.centerIn: parent
                spacing: 5
                layoutDirection: chip.back ? Qt.RightToLeft : Qt.LeftToRight
                PC3.Label { text: chip.text; font.pixelSize: 12 }
                Kirigami.Icon { source: chip.sign; implicitWidth: 12; implicitHeight: 12; isMask: true; color: Kirigami.Theme.textColor }
            }
        }
    }
    component RoundButton: PC3.AbstractButton {
        id: round
        property bool dot: false
        implicitWidth: 40
        implicitHeight: 40
        hoverEnabled: true
        Accessible.name: text
        PC3.ToolTip { text: round.text; visible: round.hovered && !page.powerOpen }
        background: Glow { hovered: round.hovered || round.visualFocus || round.checked; pressed: round.pressed }
        contentItem: Item {
            Kirigami.Icon { anchors.centerIn: parent; width: 20; height: 20; source: round.icon.name; isMask: true; color: Kirigami.Theme.textColor }
            Rectangle { visible: round.dot; x: 24; y: 5; width: 9; height: 9; radius: 5; color: Kirigami.Theme.highlightColor }
        }
    }
    // One line in a list: icon, name, second line
    component Line: Item {
        id: line
        required property int index
        required property var model
        property bool two: true
        readonly property var list: ListView.view ?? GridView.view
        readonly property string second: String(model.description ?? "")
        width: ListView.view ? ListView.view.width : GridView.view?.cellWidth ?? 0
        height: 50
        Accessible.role: Accessible.ListItem
        Accessible.name: model.display ?? ""
        Accessible.onPressAction: page.start(list.model, index)
        Glow { anchors.margins: 1; hovered: lineArea.containsMouse; pressed: lineArea.pressed; chosen: line.list?.currentIndex === line.index && line.list.marks }
        Kirigami.Icon { id: lineIcon; x: 10; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 30; source: line.model.decoration; animated: false; roundToIconSize: false }
        Column {
            anchors { left: lineIcon.right; leftMargin: 11; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
            PC3.Label { width: parent.width; text: line.model.display ?? ""; elide: Text.ElideRight; textFormat: Text.PlainText; maximumLineCount: 1 }
            PC3.Label {
                width: parent.width
                visible: line.two && line.second !== "" && line.second !== line.model.display
                text: line.second
                textFormat: Text.PlainText
                elide: Text.ElideMiddle
                maximumLineCount: 1
                font.pixelSize: 11
                opacity: 0.62
            }
        }
        MouseArea {
            id: lineArea
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: mouse => {
                if (mouse.button === Qt.RightButton) {
                    actions.show(line, line.list.model, line.index, line.model, mouse.x, mouse.y);
                } else {
                    page.start(line.list.model, line.index);
                }
            }
        }
    }

    ActionMenu { id: actions; menu: page.menu }

    // ---------------------------------------------------------------- search
    PC3.TextField {
        id: search
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
        height: 40
        leftPadding: 42
        rightPadding: 40
        focus: true
        font.pixelSize: 14
        placeholderText: page.menu.tr("Apps, Dateien und Einstellungen suchen", "Search for apps, files and settings")
        Accessible.name: placeholderText
        background: Rectangle {
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.07)
            border { width: search.activeFocus ? 2 : 1; color: search.activeFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.16) }
        }
        Keys.priority: Keys.BeforeItem
        Keys.onPressed: event => {
            if ((event.key === Qt.Key_Left || event.key === Qt.Key_Right) && (page.searching || pinned.currentIndex < 0)) {
                return;
            }
            page.key(event);
        }
        onTextChanged: page.powerOpen = false
        Kirigami.Icon { x: 15; anchors.verticalCenter: parent.verticalCenter; width: 17; height: 17; source: "search-symbolic"; isMask: true; color: Kirigami.Theme.textColor; opacity: 0.75 }
        PC3.AbstractButton {
            visible: page.searching
            anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
            width: 26
            height: 26
            hoverEnabled: true
            Accessible.name: page.menu.tr("Suche leeren", "Clear the search")
            background: Glow { radius: 13; hovered: parent.hovered }
            contentItem: Item { Kirigami.Icon { anchors.centerIn: parent; width: 14; height: 14; source: "window-close-symbolic"; isMask: true; color: Kirigami.Theme.textColor } }
            onClicked: { search.clear(); search.forceActiveFocus(); }
        }
    }

    // ---------------------------------------------------------------- pinned and recent
    Item {
        id: home
        anchors { left: parent.left; right: parent.right; top: search.bottom; bottom: footer.top; topMargin: 8; leftMargin: 12; rightMargin: 12 }
        readonly property bool on: !page.searching && page.view === "home"
        visible: opacity > 0
        opacity: on ? 1 : 0
        transform: Translate { x: home.on ? 0 : -24; Behavior on x { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } } }
        Behavior on opacity { NumberAnimation { duration: 140 } }

        Title { id: pinnedTitle; x: 10; height: 36; verticalAlignment: Text.AlignVCenter; text: page.menu.tr("Angeheftet", "Pinned") }
        Chip {
            anchors { right: parent.right; rightMargin: 6; verticalCenter: pinnedTitle.verticalCenter }
            text: page.menu.tr("Alle Apps", "All apps")
            sign: "go-next-symbolic"
            onClicked: { page.view = "apps"; allList.currentIndex = -1; allList.positionViewAtBeginning(); search.forceActiveFocus(); }
        }
        GridView {
            id: pinned
            anchors { left: parent.left; right: parent.right; top: pinnedTitle.bottom }
            height: page.pinnedRows * cellHeight
            readonly property bool more: count > page.cols * page.pinnedRows     // then there is a scroll bar at the right
            cellWidth: page.cell - (more ? 3 : 0)
            cellHeight: 94
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: page.menu.pinned
            currentIndex: -1
            property int moving: -1
            interactive: moving < 0
            moveDisplaced: Transition { NumberAnimation { properties: "x,y"; duration: 170; easing.type: Easing.OutCubic } }
            PC3.ScrollBar.vertical: PC3.ScrollBar { visible: pinned.more }
            delegate: Item {
                id: tile
                required property int index
                required property var model
                width: pinned.cellWidth
                height: pinned.cellHeight
                Accessible.role: Accessible.Button
                Accessible.name: model.display ?? ""
                Accessible.onPressAction: page.start(pinned.model, index)
                Glow { anchors.margins: 2; radius: 11; hovered: tileArea.containsMouse; pressed: tileArea.pressed; chosen: pinned.currentIndex === tile.index }
                Kirigami.Icon {
                    id: tileIcon
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 11 }
                    width: 42
                    height: 42
                    source: tile.model.decoration
                    animated: false
                    roundToIconSize: false
                    scale: pinned.moving === tile.index ? 1.16 : tileArea.pressed ? 0.90 : 1
                    Behavior on scale { NumberAnimation { duration: 110 } }
                }
                PC3.Label {
                    anchors { left: parent.left; right: parent.right; top: tileIcon.bottom; topMargin: 5; margins: 5 }
                    horizontalAlignment: Text.AlignHCenter
                    text: tile.model.display ?? ""
                    textFormat: Text.PlainText
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    maximumLineCount: 2
                }
                MouseArea {
                    id: tileArea
                    anchors.fill: parent
                    hoverEnabled: true
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    preventStealing: pinned.moving >= 0
                    property point from
                    property bool moved: false
                    onPressed: mouse => { from = Qt.point(mouse.x, mouse.y); moved = false; }
                    onPositionChanged: mouse => {
                        if (!(pressedButtons & Qt.LeftButton)) {
                            return;
                        }
                        if (pinned.moving < 0 && Math.abs(mouse.x - from.x) + Math.abs(mouse.y - from.y) > 14) {
                            pinned.moving = tile.index;
                            moved = true;
                        }
                        if (pinned.moving >= 0) {
                            const p = mapToItem(pinned.contentItem, mouse.x, mouse.y);
                            const to = pinned.indexAt(p.x, p.y);
                            if (to >= 0 && to !== tile.index) {
                                pinned.model.moveRow(tile.index, to);
                                pinned.moving = to;
                            }
                        }
                    }
                    onReleased: pinned.moving = -1
                    onCanceled: pinned.moving = -1
                    onClicked: mouse => {
                        if (mouse.button === Qt.RightButton) {
                            actions.show(tile, pinned.model, tile.index, tile.model, mouse.x, mouse.y);
                        } else if (!moved) {
                            page.start(pinned.model, tile.index);
                        }
                    }
                }
            }
        }

        Title { id: recentTitle; x: 10; height: 40; anchors.top: pinned.bottom; anchors.topMargin: 6; verticalAlignment: Text.AlignVCenter; text: page.menu.tr("Zuletzt verwendet", "Recent") }
        GridView {
            id: recentGrid
            anchors { left: parent.left; right: parent.right; top: recentTitle.bottom }
            height: page.recentRows * cellHeight
            cellWidth: Math.floor(width / 2)
            cellHeight: 54
            clip: true
            interactive: false
            model: page.menu.recent
            readonly property bool marks: false
            delegate: Line {}
        }
        PC3.Label {
            visible: recentGrid.count === 0
            anchors { left: parent.left; right: parent.right; top: recentTitle.bottom; margins: 10; topMargin: 4 }
            wrapMode: Text.WordWrap
            opacity: 0.62
            text: page.menu.tr("Hier findest du Dateien wieder, die du gerade benutzt hast.", "Files that you have just used can be found here again.")
        }
    }

    // ---------------------------------------------------------------- all apps
    Item {
        id: all
        anchors.fill: home
        readonly property bool on: !page.searching && page.view === "apps"
        visible: opacity > 0
        opacity: on ? 1 : 0
        transform: Translate { x: all.on ? 0 : 24; Behavior on x { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } } }
        Behavior on opacity { NumberAnimation { duration: 140 } }

        Title { id: allTitle; x: 10; height: 36; verticalAlignment: Text.AlignVCenter; text: page.menu.tr("Alle Apps", "All apps") }
        Chip {
            anchors { right: parent.right; rightMargin: 6; verticalCenter: allTitle.verticalCenter }
            text: page.menu.tr("Zurück", "Back")
            sign: "go-previous-symbolic"
            back: true
            onClicked: { page.view = "home"; search.forceActiveFocus(); }
        }
        ListView {
            id: allList
            anchors { left: parent.left; right: parent.right; top: allTitle.bottom; bottom: parent.bottom }
            clip: true
            currentIndex: -1
            readonly property bool marks: true
            model: page.menu.allApps
            onCountChanged: currentIndex = -1
            boundsBehavior: Flickable.StopAtBounds
            section.property: "group"
            section.criteria: ViewSection.FirstCharacter
            section.delegate: Title {
                required property string section
                x: 12
                height: 32
                verticalAlignment: Text.AlignVCenter
                text: section.toUpperCase()
                color: Kirigami.Theme.highlightColor
            }
            delegate: Line { height: 46; two: false }
            PC3.ScrollBar.vertical: PC3.ScrollBar {}
        }
    }

    // ---------------------------------------------------------------- search results
    Item {
        anchors.fill: home
        visible: page.searching
        ListView {
            id: found
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: neoRow.top; bottomMargin: 6 }
            clip: true
            readonly property bool marks: true
            model: page.searching && page.menu.results.count > 0 ? page.menu.results.modelForRow(0) : null
            boundsBehavior: Flickable.StopAtBounds
            currentIndex: 0
            onCountChanged: currentIndex = 0
            section.property: "group"
            section.criteria: ViewSection.FullString
            section.delegate: Title {
                required property string section
                x: 12
                height: 32
                verticalAlignment: Text.AlignVCenter
                font.pixelSize: 12
                opacity: 0.7
                text: section
            }
            delegate: Line {}
            PC3.ScrollBar.vertical: PC3.ScrollBar {}
        }
        PC3.Label {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            visible: found.count === 0
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            opacity: 0.7
            text: page.menu.tr("Nichts gefunden. Drück die Eingabetaste, um Neo zu fragen.", "Nothing found. Press Enter to ask Neo.")
        }
        Item {
            id: neoRow
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: 52
            Rectangle { anchors.fill: parent; radius: 12; color: Qt.alpha(Kirigami.Theme.highlightColor, neoArea.containsMouse ? 0.24 : 0.14) }
            Kirigami.Icon { x: 11; anchors.verticalCenter: parent.verticalCenter; width: 30; height: 30; source: "nova-neo" }
            PC3.Label {
                anchors { left: parent.left; leftMargin: 52; right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                textFormat: Text.PlainText
                elide: Text.ElideRight
                text: page.menu.tr("Neo fragen: „%1“", "Ask Neo: “%1”").replace("%1", search.text)
            }
            MouseArea { id: neoArea; anchors.fill: parent; hoverEnabled: true; onClicked: page.askNeo() }
        }
    }

    // ---------------------------------------------------------------- bottom
    Item {
        id: footer
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 60
        Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top; margins: 4; topMargin: 4 } height: 1; color: Kirigami.Theme.textColor; opacity: 0.10 }

        PC3.AbstractButton {
            id: account
            anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter; verticalCenterOffset: 3 }
            height: 44
            width: Math.min(300, face.width + personName.implicitWidth + 32)
            hoverEnabled: true
            text: person.fullName || person.loginName
            Accessible.name: text
            background: Glow { hovered: account.hovered || account.visualFocus; pressed: account.pressed }
            contentItem: Item {
                Kirigami.ShadowedRectangle {
                    id: face
                    x: 6
                    anchors.verticalCenter: parent.verticalCenter
                    width: 32
                    height: 32
                    radius: 16
                    color: Kirigami.Theme.highlightColor
                    PC3.Label {
                        anchors.centerIn: parent
                        visible: picture.status !== Image.Ready
                        text: account.text.charAt(0).toUpperCase()
                        color: Kirigami.Theme.highlightedTextColor
                        font { pixelSize: 15; weight: Font.DemiBold }
                    }
                    Kirigami.ShadowedTexture {
                        anchors.fill: parent
                        visible: picture.status === Image.Ready
                        radius: 16
                        source: Image { id: picture; source: person.faceIconUrl; sourceSize: Qt.size(64, 64); fillMode: Image.PreserveAspectCrop; cache: false }
                    }
                }
                PC3.Label { id: personName; anchors { left: face.right; leftMargin: 10; right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } text: account.text; textFormat: Text.PlainText; elide: Text.ElideRight }
            }
            onClicked: page.menu.run("nova-settings --page account")
        }
        Row {
            anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter; verticalCenterOffset: 3 }
            spacing: 4
            RoundButton { text: page.menu.tr("Dateien", "Files"); icon.name: "folder-symbolic"; onClicked: page.menu.run("xdg-open \"$HOME\"") }
            RoundButton { text: page.menu.tr("Einstellungen", "Settings"); icon.name: "configure-symbolic"; onClicked: page.menu.run("nova-settings") }
            RoundButton {
                text: page.menu.tr("Ein/Aus", "Power")
                icon.name: "system-shutdown-symbolic"
                dot: page.updateReady
                checked: page.powerOpen
                onClicked: page.powerOpen = !page.powerOpen
            }
        }
    }

    // ---------------------------------------------------------------- power
    MouseArea { anchors.fill: parent; visible: page.powerOpen; onClicked: page.powerOpen = false }
    Kirigami.ShadowedRectangle {
        id: power
        anchors { right: parent.right; rightMargin: 14; bottom: footer.top; bottomMargin: 4 }
        width: page.updateReady ? 292 : 224
        height: powerList.implicitHeight + 12
        radius: 13
        color: Kirigami.Theme.backgroundColor
        border { width: 1; color: Qt.alpha(Kirigami.Theme.textColor, 0.14) }
        shadow { size: 26; color: Qt.rgba(0, 0, 0, 0.42); yOffset: 5 }
        transformOrigin: Item.BottomRight
        visible: opacity > 0
        opacity: page.powerOpen ? 1 : 0
        scale: page.powerOpen ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: 110 } }
        Behavior on scale { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }

        component PowerRow: PC3.AbstractButton {
            id: entry
            property bool strong: false
            Layout.fillWidth: true
            implicitHeight: 38
            hoverEnabled: true
            Accessible.name: text
            background: Glow { hovered: entry.hovered || entry.visualFocus; pressed: entry.pressed }
            contentItem: Item {
                Kirigami.Icon { id: entryIcon; x: 10; anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18; source: entry.icon.name; isMask: true; color: entry.strong ? Kirigami.Theme.highlightColor : Kirigami.Theme.textColor }
                PC3.Label { anchors { left: entryIcon.right; leftMargin: 12; right: parent.right; verticalCenter: parent.verticalCenter } text: entry.text; elide: Text.ElideRight; font.weight: entry.strong ? Font.DemiBold : Font.Normal }
            }
        }
        ColumnLayout {
            id: powerList
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 6 }
            spacing: 1
            PowerRow { visible: page.updateReady; strong: true; icon.name: "system-software-update-symbolic"; text: page.menu.tr("Aktualisieren und neu starten", "Update and restart"); onClicked: page.leave(() => page.menu.run("/usr/libexec/novaos/nova-power update-restart")) }
            PowerRow { visible: page.updateReady; strong: true; icon.name: "system-shutdown-symbolic"; text: page.menu.tr("Aktualisieren und herunterfahren", "Update and shut down"); onClicked: page.leave(() => page.menu.run("/usr/libexec/novaos/nova-power update-off")) }
            Rectangle { visible: page.updateReady; Layout.fillWidth: true; Layout.margins: 5; implicitHeight: 1; color: Kirigami.Theme.textColor; opacity: 0.12 }
            PowerRow { visible: page.menu.session?.canLock ?? false; icon.name: "system-lock-screen-symbolic"; text: page.menu.tr("Sperren", "Lock"); onClicked: page.leave(() => page.menu.session.lock()) }
            PowerRow { visible: page.menu.session?.canSuspend ?? false; icon.name: "system-suspend-symbolic"; text: page.menu.tr("Energie sparen", "Sleep"); onClicked: page.leave(() => page.menu.session.suspend()) }
            PowerRow { visible: page.menu.session?.canLogout ?? false; icon.name: "system-log-out-symbolic"; text: page.menu.tr("Abmelden", "Log out"); onClicked: page.leave(() => page.menu.session.requestLogout()) }
            PowerRow { visible: page.menu.session?.canReboot ?? false; icon.name: "system-reboot-symbolic"; text: page.menu.tr("Neu starten", "Restart"); onClicked: page.leave(() => page.updateReady ? page.menu.run("/usr/libexec/novaos/nova-power restart") : page.menu.session.requestReboot()) }
            PowerRow { visible: page.menu.session?.canShutdown ?? false; icon.name: "system-shutdown-symbolic"; text: page.menu.tr("Herunterfahren", "Shut down"); onClicked: page.leave(() => page.updateReady ? page.menu.run("/usr/libexec/novaos/nova-power off") : page.menu.session.requestShutdown()) }
        }
    }
    function leave(action) {
        powerOpen = false;
        menu.close();
        action();
    }
}
