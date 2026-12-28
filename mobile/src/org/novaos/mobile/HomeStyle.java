package org.novaos.mobile;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.drawable.GradientDrawable;

/** Local launcher preferences. Keep separate from the user's saved app order. */
final class HomeStyle {
    static final String SEARCH = "show_search", PLAYER = "player", SWIPE = "swipe_down";

    static int swipe(Context c) {
        int value = prefs(c).getInt(SWIPE, 0);
        return value >= 0 && value <= 3 ? value : 0;
    }

    static final String COLOR = "color", DENSE = "dense", LABELS = "labels",
            WIDGETS = "widgets", BADGES = "badges", DOCK = "dock_";
    static final int[] NAMES = {R.string.style_orbit, R.string.style_dusk, R.string.style_tide};
    private static final int[] ACCENTS = {0xFFBBCEFF, 0xFFFFCCAC, 0xFF89F2DB};

    private HomeStyle() {}

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("home_style", Context.MODE_PRIVATE);
    }

    static int color(Context c) {
        int n = prefs(c).getInt(COLOR, 0);
        return n >= 0 && n < NAMES.length ? n : 0;
    }

    static int accent(Context c) {
        return ACCENTS[color(c)];
    }

    static GradientDrawable surface(Context c, boolean selected, int radius) {
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                selected ? new int[] {accent(c), accent(c)} : new int[] {0x96364462, 0xAD101427});
        g.setCornerRadius(Ui.dp(c, radius));
        g.setStroke(Math.max(1, Ui.dp(c, .7f)), selected ? 0x80FFFFFF : 0x36FFFFFF);
        return g;
    }
}
