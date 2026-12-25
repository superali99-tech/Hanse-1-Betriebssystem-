// Starts small commands (dark design, night light, apps).
import QtQuick
import org.kde.plasma.plasma5support as P5Support

P5Support.DataSource {
    id: runner

    property int count: 0
    engine: "executable"
    onNewData: (source, data) => disconnectSource(source)

    function run(command) {   // the counter makes every call a new one
        count++;
        connectSource(command + " #" + count);
    }
}
