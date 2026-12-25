// Runs a small command and reads its answer.
import QtQuick
import org.kde.plasma.plasma5support as P5Support

P5Support.DataSource {
    signal answer(string text)

    engine: "executable"
    onNewData: (source, data) => {
        disconnectSource(source);
        answer(String(data["stdout"]).trim());
    }
    function run(command) {
        connectSource(command);
    }
}
