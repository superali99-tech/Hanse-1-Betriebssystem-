package org.novaos.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Sticky store navigation and scrollable controls for the selected catalogue. */
final class MarketBar {
    private static final int FILL = ViewGroup.LayoutParams.MATCH_PARENT, WRAP = ViewGroup.LayoutParams.WRAP_CONTENT;
    private static final int[] TABS = {R.string.market_discover, R.string.nova, R.string.market_saved, R.string.market_updates};
    private static final String[] SOURCES = {"", "nova", StoreApp.FDROID, StoreApp.PLAY};
    private final Activity a;
    private final MarketFilter filter;
    private final Runnable changed;
    private final TextView[] tabs = new TextView[TABS.length];
    private final TextView category, source, installed, reset, info, retry, count;
    private final String[] categories, sources;
    private final View spotlight, options, updates;
    private final EditText search;

    MarketBar(Activity a, LinearLayout content, MarketFilter filter, String[] categories,
              Runnable changed, Runnable check) {
        this.a = a;
        this.filter = filter;
        this.changed = changed;
        this.categories = categories;
        sources = new String[] {a.getString(R.string.market_source), "Nova", "F-Droid", "Google Play"};
        search = Page.search(a, R.string.store_search, q -> {
            filter.query = q;
            refresh();
        });

        LinearLayout bar = new LinearLayout(a);
        bar.setGravity(Gravity.CENTER);
        for (int i = 0; i < tabs.length; i++) {
            int tab = i;
            TextView t = chip(a.getString(TABS[i]), v -> {
                if (filter.tab == tab) return;
                filter.tab = tab;
                if (search.length() > 0) search.setText("");
                search.clearFocus();
                a.getSystemService(android.view.inputmethod.InputMethodManager.class)
                        .hideSoftInputFromWindow(v.getWindowToken(), 0);
                refresh();
            });
            t.setPadding(dp(2), dp(6), dp(2), dp(6));
            t.setMinHeight(dp(44));
            tabs[i] = t;
            bar.addView(t, new LinearLayout.LayoutParams(0, WRAP, i == 1 ? .75f : 1.15f));
        }
        View status = a.findViewById(R.id.page_status);
        LinearLayout parent = (LinearLayout) status.getParent();
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(FILL, WRAP);
        lp.setMargins(dp(10), dp(6), dp(10), dp(9));
        parent.addView(bar, parent.indexOfChild(status), lp);

        spotlight = spotlight();
        content.addView(spotlight, new LinearLayout.LayoutParams(FILL, WRAP));
        HorizontalScrollView scroll = new HorizontalScrollView(a);
        scroll.setHorizontalScrollBarEnabled(false);
        LinearLayout choices = new LinearLayout(a);
        choices.setPadding(0, dp(12), 0, dp(2));
        reset = chip(a.getString(R.string.market_reset), v -> {
            filter.category = filter.source = "";
            filter.installedOnly = false;
            refresh();
        });
        category = chip("", v -> choose(true));
        source = chip("", v -> choose(false));
        installed = chip(a.getString(R.string.market_installed), v -> {
            filter.installedOnly = !filter.installedOnly;
            refresh();
        });
        for (TextView t : new TextView[] {category, source, installed}) {
            LinearLayout.LayoutParams chip = new LinearLayout.LayoutParams(WRAP, WRAP);
            chip.rightMargin = dp(6);
            choices.addView(t, chip);
        }
        scroll.addView(choices);
        options = scroll;
        content.addView(options);
        LinearLayout panel = new LinearLayout(a);
        panel.setBackground(HomeStyle.surface(a, false, 20));
        panel.setGravity(Gravity.CENTER_VERTICAL);
        panel.setPadding(dp(16), dp(14), dp(12), dp(14));
        LinearLayout message = new LinearLayout(a);
        message.setOrientation(LinearLayout.VERTICAL);
        message.setPadding(0, 0, dp(10), 0);
        message.addView(Ui.text(a, a.getString(R.string.market_scope), 13, HomeStyle.accent(a), true));
        info = Ui.text(a, "", 14, Color.WHITE, false);
        info.setPadding(0, dp(5), 0, 0);
        message.addView(info);
        panel.addView(message, new LinearLayout.LayoutParams(0, WRAP, 1));
        retry = chip(a.getString(R.string.market_check), v -> check.run());
        style(retry, true);
        panel.addView(retry);
        updates = panel;
        content.addView(updates);
        count = Ui.text(a, "", 13, HomeStyle.accent(a), true);
        LinearLayout summary = new LinearLayout(a);
        summary.setGravity(Gravity.CENTER_VERTICAL | Gravity.END);
        count.setPadding(dp(4), dp(6), 0, 0);
        summary.addView(count, new LinearLayout.LayoutParams(0, WRAP, 1));
        reset.setTextColor(HomeStyle.accent(a));
        summary.addView(reset);
        content.addView(summary);
    }

    void restore(Bundle state) {
        if (state == null) return;
        filter.tab = state.getInt("tab");
        filter.source = state.getString("source", "");
        filter.category = state.getString("category", "");
        filter.installedOnly = state.getBoolean("installed");
        search.setText(state.getString("query", ""));
        search.setSelection(search.length());
    }

    void save(Bundle state) {
        state.putInt("tab", filter.tab);
        state.putString("source", filter.source);
        state.putString("category", filter.category);
        state.putString("query", filter.query);
        state.putBoolean("installed", filter.installedOnly);
    }

    private int dp(int value) { return Ui.dp(a, value); }

    private void refresh() {
        changed.run();
        a.findViewById(R.id.scroller).scrollTo(0, 0);
    }

    private TextView chip(String label, View.OnClickListener tap) {
        TextView t = Ui.text(a, label, 12, Color.WHITE, true);
        t.setGravity(Gravity.CENTER);
        t.setPadding(dp(12), dp(7), dp(12), dp(7));
        t.setMinHeight(dp(40));
        t.setOnClickListener(tap);
        t.setFocusable(true);
        return t;
    }

    private void style(TextView t, boolean on) {
        t.setSelected(on);
        t.setTextColor(on ? 0xFF0D1932 : 0xFFE0E7FF);
        t.setBackground(HomeStyle.surface(a, on, 24));
    }

    private View spotlight() {
        FrameLayout banner = new FrameLayout(a);
        banner.setBackground(HomeStyle.surface(a, false, 24));
        banner.setClipToOutline(true);
        OrbitBackground sky = new OrbitBackground(a, 40);
        sky.setStyle(2);
        banner.addView(sky, new FrameLayout.LayoutParams(FILL, FILL));
        LinearLayout row = new LinearLayout(a);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(20), dp(17), dp(12), dp(18));
        LinearLayout words = new LinearLayout(a);
        words.setOrientation(LinearLayout.VERTICAL);
        TextView pick = Ui.text(a, a.getString(R.string.market_pick).toUpperCase(java.util.Locale.getDefault()),
                11, 0xFF97FFEC, true);
        pick.setLetterSpacing(.15f);
        words.addView(pick);
        TextView title = Ui.text(a, a.getString(R.string.market_feature), 23, Color.WHITE, true);
        title.setBreakStrategy(android.text.Layout.BREAK_STRATEGY_BALANCED);
        title.setPadding(0, dp(4), 0, dp(10));
        words.addView(title);
        words.addView(Ui.text(a, a.getString(R.string.app_weather) + "   →", 13, Color.WHITE, true));
        row.addView(words, new LinearLayout.LayoutParams(0, WRAP, 1));
        ImageView cloud = new ImageView(a);
        cloud.setImageResource(R.drawable.ic_weather_home);
        row.addView(cloud, new LinearLayout.LayoutParams(dp(96), dp(82)));
        banner.addView(row);
        banner.setOnClickListener(v -> a.startActivity(new Intent(a, NovaAppDetailActivity.class)
                .putExtra(NovaAppDetailActivity.EXTRA_KEY, "weather")));
        return banner;
    }

    private void choose(boolean byCategory) {
        String[] keys = byCategory ? categories : SOURCES;
        String[] labels = new String[keys.length];
        int selected = 0;
        for (int i = 0; i < keys.length; i++) {
            labels[i] = byCategory ? a.getString(i == 0 ? R.string.market_every : StoreCatalog.category(keys[i])) : sources[i];
            if (keys[i].equals(byCategory ? filter.category : filter.source)) selected = i;
        }
        new AlertDialog.Builder(a).setTitle(byCategory ? R.string.market_categories : R.string.market_source)
                .setSingleChoiceItems(labels, selected, (dialog, i) -> {
                    if (byCategory) filter.category = keys[i];
                    else filter.source = keys[i];
                    dialog.dismiss();
                    refresh();
                }).setNegativeButton(R.string.cancel, null).show();
    }

    void render(int found, int pending, boolean checking, boolean failed) {
        boolean discover = filter.tab == MarketFilter.DISCOVER;
        boolean checkingTab = filter.tab == MarketFilter.UPDATES;
        for (int i = 0; i < tabs.length; i++) {
            TextView tab = tabs[i];
            tab.setSelected(i == filter.tab);
            tab.setBackground(i == filter.tab ? HomeStyle.surface(a, true, 24) : null);
            tab.setTextColor(i == filter.tab ? 0xFF0D1932 : 0xFFCDD4ED);
        }
        spotlight.setVisibility(discover && !filter.refined() && filter.query.isEmpty() ? View.VISIBLE : View.GONE);
        options.setVisibility(discover ? View.VISIBLE : View.GONE);
        updates.setVisibility(checkingTab ? View.VISIBLE : View.GONE);
        if (discover) {
            category.setText(a.getString(filter.category.isEmpty() ? R.string.market_categories :
                    StoreCatalog.category(filter.category)) + "  ▾");
            for (int i = 0; i < SOURCES.length; i++) {
                if (SOURCES[i].equals(filter.source)) source.setText(sources[i] + "  ▾");
            }
            style(category, !filter.category.isEmpty());
            style(source, !filter.source.isEmpty());
            style(installed, filter.installedOnly);
        }
        reset.setVisibility(discover && filter.refined() ? View.VISIBLE : View.GONE);
        count.setVisibility(found > 0 && (filter.refined() && discover || !filter.query.isEmpty()
                || filter.tab == MarketFilter.SAVED) ? View.VISIBLE : View.GONE);
        count.setText(found == 1 ? a.getString(R.string.market_one) : a.getString(R.string.market_items, found));
        retry.setVisibility(checking ? View.GONE : View.VISIBLE);
        info.setText(checking ? a.getString(R.string.market_checking)
                : failed ? a.getString(R.string.market_unavailable)
                : pending == 0 ? a.getString(R.string.market_none)
                : pending == 1 ? a.getString(R.string.market_single_update)
                : a.getString(R.string.market_left, pending));
    }
}
