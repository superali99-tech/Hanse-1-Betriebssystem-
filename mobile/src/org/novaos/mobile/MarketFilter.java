package org.novaos.mobile;

/** One catalogue entry per package. Discovery filters stay local to the Discover tab. */
final class MarketFilter {
    static final int DISCOVER = 0, NOVA = 1, SAVED = 2, UPDATES = 3;
    int tab = DISCOVER;
    String category = "", source = "", query = "";
    boolean installedOnly;

    boolean refined() {
        return installedOnly || !category.isEmpty() || !source.isEmpty();
    }

    boolean matches(StoreApp external, String text, boolean installed, boolean saved, boolean update) {
        switch (tab) {
            case NOVA:
                if (external != null) return false;
                break;
            case SAVED:
                if (!saved) return false;
                break;
            case UPDATES:
                if (!update) return false;
                break;
            default:
                if (installedOnly && !installed) return false;
                if (!source.isEmpty() && !source.equals(external == null ? "nova" : external.source)) return false;
                if (!category.isEmpty() && (external == null || !("empfohlen".equals(category)
                        ? external.recommended : category.equals(external.category)))) return false;
        }
        return query.isEmpty() || Search.matches(query, text);
    }
}
