// Energy saving and "stay awake" (package powerdevil).
import QtQuick
import org.kde.plasma.private.batterymonitor

QtObject {
    id: power

    readonly property bool saverAvailable: profiles.isPowerProfileDaemonInstalled && Array.from(profiles.profiles).includes("power-saver")
    readonly property bool saverOn: profiles.activeProfile === "power-saver"
    readonly property bool awake: inhibition.isManuallyInhibited

    function setSaver(on) {
        profiles.setProfile(on ? "power-saver" : "balanced");
    }
    function setAwake(on, reason) {
        if (on) {
            inhibition.inhibit(reason);
        } else {
            inhibition.uninhibit();
        }
    }

    readonly property PowerProfilesControl profiles: PowerProfilesControl { isSilent: true }
    readonly property InhibitionControl inhibition: InhibitionControl { isSilent: true }
}
