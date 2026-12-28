package org.novaos.mobile;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.view.ViewGroup;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

/** Nova keys have no dots and cannot collide with external package IDs. */
final class StoreBookmarks {
    private StoreBookmarks() {}

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences("store_bookmarks", Context.MODE_PRIVATE);
    }

    static Set<String> saved(Context context) {
        return prefs(context).getStringSet("saved", Collections.emptySet());
    }

    static void header(Activity a, String key) {
        ViewGroup header = (ViewGroup) a.findViewById(R.id.page_title).getParent().getParent();
        header.addView(button(a, key, () -> {}));
    }

    static ImageButton button(Context c, String key, Runnable changed) {
        ImageButton b = new ImageButton(c);
        b.setBackgroundResource(android.R.drawable.list_selector_background);
        b.setScaleType(ImageView.ScaleType.FIT_CENTER);
        int p = Ui.dp(c, 11);
        b.setPadding(p, p, p, p);
        b.setLayoutParams(new LinearLayout.LayoutParams(Ui.dp(c, 46), Ui.dp(c, 46)));
        render(b, saved(c).contains(key));
        b.setOnClickListener(v -> {
            Set<String> copy = new HashSet<>(saved(c));
            boolean added = copy.add(key);
            if (!added) copy.remove(key);
            prefs(c).edit().putStringSet("saved", copy).apply();
            render(b, added);
            changed.run();
        });
        return b;
    }

    static void render(ImageButton b, boolean saved) {
        b.setSelected(saved);
        b.setImageResource(saved ? R.drawable.ic_market_saved : R.drawable.ic_market_save);
        b.setColorFilter(saved ? HomeStyle.accent(b.getContext()) : 0xFFD8E1FA);
        b.setContentDescription(b.getContext().getString(saved ? R.string.market_remove : R.string.market_save));
    }
}
