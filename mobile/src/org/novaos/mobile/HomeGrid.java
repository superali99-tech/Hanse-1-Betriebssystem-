package org.novaos.mobile;

/** Measured in dp. Always leave room for apps, even in a short split-screen window. */
final class HomeGrid {
    final int columns, rows, header, player;

    HomeGrid(int width, int height, boolean dense, boolean labels, boolean widgets, boolean music, float fontScale) {
        columns = Greeting.columns(width, dense ? 68 : 84, width < 304 ? 3 : 4, dense ? 9 : 7);
        int cell = (dense ? 65 : 75) + (labels ? Math.round(17 * Math.max(1, fontScale)) : 0);
        player = music && height >= cell + 76 && width >= 300 ? 76 : 0;
        int available = height - player;
        header = widgets && available >= cell + 116 ? Math.min(196, Math.max(116, available / 3)) : 0;
        rows = DrawerOrder.rows(available - header, cell);
    }

    int capacity() {
        return columns * rows;
    }
}
