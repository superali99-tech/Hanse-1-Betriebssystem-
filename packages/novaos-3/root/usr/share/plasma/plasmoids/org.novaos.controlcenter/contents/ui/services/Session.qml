// Lock and switch off (package plasma-workspace).
import QtQuick
import org.kde.plasma.private.sessions

QtObject {
    id: session

    readonly property bool canLock: management.canLock
    function lock() { management.lock(); }
    function leave() { management.requestLogoutPrompt(); }

    readonly property SessionManagement management: SessionManagement {}
}
