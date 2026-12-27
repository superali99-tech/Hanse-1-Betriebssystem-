package org.novaos.mobile;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

/** A single directory snapshot. Sorting and searching it require no further storage access. */
final class Folder {
    static final int NAME = 0, NEWEST = 1, SIZE = 2;

    static final class Entry {
        final File file;
        final boolean directory;
        final long size, changed;

        Entry(File file) {
            this.file = file;
            directory = file.isDirectory();
            size = directory ? 0 : file.length();
            changed = file.lastModified();
        }
    }

    private Folder() {}

    static List<Entry> read(File folder) {
        List<Entry> out = new ArrayList<>();
        File[] children = folder.listFiles();
        if (children != null) {
            for (File file : children) {
                if (Thread.currentThread().isInterrupted()) break;
                if (!file.getName().startsWith(".")) out.add(new Entry(file));
            }
        }
        return out;
    }

    static void sort(List<Entry> entries, int mode) {
        entries.sort((a, b) -> {
            if (a.directory != b.directory) return a.directory ? -1 : 1;
            int by = mode == NEWEST ? Long.compare(b.changed, a.changed)
                    : mode == SIZE ? Long.compare(b.size, a.size) : 0;
            return by != 0 ? by : a.file.getName().compareToIgnoreCase(b.file.getName());
        });
    }
}
