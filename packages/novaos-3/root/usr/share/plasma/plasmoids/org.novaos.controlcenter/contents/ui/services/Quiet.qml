// "Do not disturb" of the Plasma notifications: until it is switched off again.
import QtQuick
import org.kde.notificationmanager as NotificationManager

QtObject {
    id: quiet

    readonly property bool available: NotificationManager.Server.valid
    property int ticks: 0
    readonly property bool on: {
        ticks;
        const until = settings.notificationsInhibitedUntil;
        return (!isNaN(until.getTime()) && Date.now() < until.getTime()) || settings.notificationsInhibitedByApplication;
    }

    function setOn(value) {
        if (value) {
            const until = new Date();
            until.setFullYear(until.getFullYear() + 1);
            settings.notificationsInhibitedUntil = until;
        } else {
            settings.notificationsInhibitedUntil = undefined;
            settings.revokeApplicationInhibitions();
        }
        settings.save();
        ticks++;
    }

    readonly property NotificationManager.Settings settings: NotificationManager.Settings {}
}
