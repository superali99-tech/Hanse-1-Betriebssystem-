// The menu of the right mouse button: what the app offers, pin to start, pin to the taskbar.
import QtQuick
import org.kde.plasma.extras as PlasmaExtras

Item {
    id: root

    required property var menu
    property var list: []
    property var source: null          // the model
    property int row: -1

    function show(item, model, index, data, x, y) {
        const favorites = root.menu.pinned;
        const id = data.favoriteId ?? "";
        const out = [];
        if (id !== "" && favorites.enabled) {
            const pinned = favorites.isFavorite(id);
            out.push({ text: pinned ? root.menu.tr("Von Start lösen", "Unpin from Start") : root.menu.tr("An Start anheften", "Pin to Start"),
                       icon: pinned ? "window-unpin" : "window-pin", own: () => pinned ? favorites.removeFavorite(id) : favorites.addFavorite(id) });
        }
        const more = data.hasActionList ? Array.from(data.actionList ?? []) : [];
        if (more.length > 0 && out.length > 0) {
            out.push({ type: "separator" });
        }
        list = [];
        source = model;
        row = index;
        list = out.concat(more);
        if (list.length > 0) {
            popup.visualParent = item;
            popup.open(x, y);
        }
    }

    PlasmaExtras.Menu {
        id: popup
        placement: PlasmaExtras.Menu.BottomPosedLeftAlignedPopup
    }
    Component { id: subMenu; PlasmaExtras.Menu {} }
    Component {
        id: entry
        PlasmaExtras.MenuItem {
            id: item
            required property var modelData
            readonly property PlasmaExtras.Menu sub: modelData.subActions ? subMenu.createObject(this, { visualParent: action }) : null
            text: modelData.text ?? ""
            enabled: modelData.type !== "title" && (modelData.enabled ?? true)
            separator: modelData.type === "separator"
            section: modelData.type === "title"
            icon: modelData.icon ?? null
            checkable: modelData.checkable ?? false
            checked: modelData.checked ?? false
            readonly property Instantiator parts: Instantiator {
                active: item.sub !== null
                model: item.modelData.subActions
                delegate: entry
                onObjectAdded: (index, object) => item.sub.addMenuItem(object)
                onObjectRemoved: (index, object) => item.sub.removeMenuItem(object)
            }
            onClicked: {
                if (modelData.own) {
                    modelData.own();
                } else if (root.source.trigger(root.row, modelData.actionId, modelData.actionArgument)) {
                    root.menu.close();
                }
            }
        }
    }
    Instantiator {
        model: root.list
        delegate: entry
        onObjectAdded: (index, object) => popup.addMenuItem(object)
        onObjectRemoved: (index, object) => popup.removeMenuItem(object)
    }
}
