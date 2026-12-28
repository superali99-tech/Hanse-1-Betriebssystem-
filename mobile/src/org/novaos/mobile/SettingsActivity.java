package org.novaos.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.provider.Settings;
import android.text.TextUtils;
import android.text.format.Formatter;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;

/** Grouped settings. Device controls open Android's own pages, launcher switches take effect locally. */
public class SettingsActivity extends Activity {
    private static final int BLUE = 0xFF96C2FF, GREEN = 0xFF65E2C3, GOLD = 0xFFFFC591,
            PINK = 0xFFFFA9C6, VIOLET = 0xFFC0ADFF;
    private static final int FILL = ViewGroup.LayoutParams.MATCH_PARENT, WRAP = ViewGroup.LayoutParams.WRAP_CONTENT;
    private final List<LinearLayout> groups = new ArrayList<>();
    private LinearLayout content, group, metrics;
    private EditText search;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        content = Page.setup(this, R.string.qs_settings, UpdateFacts.title());
        content.setPaddingRelative(content.getPaddingStart(), dp(9), content.getPaddingEnd(), 0);
        search = Page.search(this, R.string.prefs_find, q -> {
            filter(q);
            findViewById(R.id.scroller).scrollTo(0, 0);
        });
        if (state != null) search.setText(state.getString("query", ""));
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        out.putString("query", search.getText().toString());
        super.onSaveInstanceState(out);
    }

    @Override protected void onResume() {
        super.onResume();
        render();
    }

    private void render() {
        Page.refreshBackground(this);
        content.removeAllViews();
        groups.clear();
        section(0);
        String email = Profile.email(this), name = Profile.name(this);
        String profile = name.isEmpty() ? getString(R.string.prefs_profile) : name;
        View account = item(R.drawable.ic_account, VIOLET, profile,
                email.isEmpty() ? getString(R.string.prefs_account) : email, v -> open(AccountActivity.class));
        account.setTag(profile + " " + email + " " + getString(R.string.prefs_account) + " " + getString(R.string.account_title));
        group.setBackground(HomeStyle.surface(this, false, 24));
        metrics = new LinearLayout(this);
        metrics.setPadding(0, dp(10), 0, 0);
        content.addView(metrics);
        Intent power = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int level = power == null ? -1 : power.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
        int scale = power == null ? 0 : power.getIntExtra(BatteryManager.EXTRA_SCALE, 0);
        int battery = scale <= 0 || level < 0 ? -1 : Math.round(100f * level / scale);
        metric(R.string.qs_battery, battery < 0 ? "—" : battery + " %", battery / 100f,
                Settings.ACTION_BATTERY_SAVER_SETTINGS, GREEN);
        StatFs disk = new StatFs(Environment.getDataDirectory().getPath());
        long free = disk.getAvailableBytes();
        metric(R.string.prefs_storage, getString(R.string.prefs_free, Formatter.formatShortFileSize(this, free)),
                1f - (float) free / Math.max(1, disk.getTotalBytes()), Settings.ACTION_INTERNAL_STORAGE_SETTINGS, BLUE);

        section(R.string.prefs_personal);
        link(R.drawable.ic_spark, VIOLET, R.string.style_title, getString(R.string.style_summary), v -> open(AppearanceActivity.class));
        link(R.drawable.ic_forward, BLUE, R.string.prefs_down, gestures()[HomeStyle.swipe(this)], v -> chooseGesture());
        toggle(R.drawable.ic_search_s, GREEN, R.string.prefs_searchbar, HomeStyle.SEARCH);
        toggle(R.drawable.ic_music, PINK, R.string.prefs_player, HomeStyle.PLAYER);
        link(R.drawable.ic_home_set, GOLD, R.string.set_home, null, v -> Launch.settings(this, Settings.ACTION_HOME_SETTINGS));

        section(R.string.prefs_manage);
        UpdateInfo update = Updates.systemPending(this);
        String status = update != null ? getString(R.string.update_available) + " · NovaOS " + update.label()
                : UpdateFacts.title() + "  ·  " + getString(R.string.prefs_update_check);
        link(R.drawable.ic_refresh, BLUE, R.string.update_title, status, v -> open(UpdateActivity.class));
        link(R.drawable.ic_store, VIOLET, R.string.app_store, getString(R.string.market_updates) + " · " +
                getString(R.string.market_saved), v -> open(StoreActivity.class));
        addSwitch(R.drawable.ic_inbox, BLUE, R.string.prefs_news, AppNews.enabled(this),
                on -> AppNews.setEnabled(this, on));
        device(R.drawable.ic_list, GOLD, R.string.prefs_installed, Settings.ACTION_MANAGE_APPLICATIONS_SETTINGS);
        link(R.drawable.ic_spark, GREEN, R.string.prefs_models, null, v -> open(NovaModelsActivity.class));
        link(R.drawable.ic_weather_home, GOLD, R.string.app_weather, getString(R.string.weather_pick), v -> open(WeatherActivity.class));
        link(R.drawable.ic_list, BLUE, R.string.prefs_history, null, v -> UpdateNotes.history(this, R.string.prefs_history));

        section(R.string.prefs_connect);
        device(R.drawable.ic_network, BLUE, R.string.qs_wifi, Settings.ACTION_WIFI_SETTINGS)
                .setTag(getString(R.string.prefs_network));
        device(R.drawable.ic_bluetooth_s, VIOLET, R.string.qs_bluetooth, Settings.ACTION_BLUETOOTH_SETTINGS);
        device(R.drawable.ic_antenna, GREEN, R.string.prefs_net, Settings.ACTION_WIRELESS_SETTINGS);

        section(R.string.prefs_device);
        device(R.drawable.ic_display, GOLD, R.string.qs_display, Settings.ACTION_DISPLAY_SETTINGS);
        device(R.drawable.ic_sound, PINK, R.string.qs_sound, Settings.ACTION_SOUND_SETTINGS);
        device(R.drawable.ic_date, BLUE, R.string.prefs_date, Settings.ACTION_DATE_SETTINGS);
        device(R.drawable.ic_map, VIOLET, R.string.prefs_system_language, Settings.ACTION_LOCALE_SETTINGS);
        device(R.drawable.ic_chat, GREEN, R.string.prefs_language, Settings.ACTION_INPUT_METHOD_SETTINGS);
        device(R.drawable.ic_account, VIOLET, R.string.prefs_access, Settings.ACTION_ACCESSIBILITY_SETTINGS);

        section(R.string.prefs_safety);
        link(R.drawable.ic_lock, VIOLET, R.string.account_app_lock, getString(AppLock.secure(this)
                ? (AppLock.enabled(this) ? R.string.account_lock_on : R.string.account_lock_off)
                : R.string.account_app_lock_needs), v -> open(AccountActivity.class));
        link(R.drawable.ic_shield, GREEN, R.string.prefs_app, getString(R.string.prefs_app_sub), v -> appDetails());
        link(R.drawable.ic_inbox, GOLD, R.string.prefs_notifications, null, v -> notifications());
        device(R.drawable.ic_location, PINK, R.string.prefs_location, Settings.ACTION_LOCATION_SOURCE_SETTINGS);
        device(R.drawable.ic_fingerprint, BLUE, R.string.account_security, Settings.ACTION_SECURITY_SETTINGS);

        section(R.string.prefs_system);
        link(R.drawable.ic_info, BLUE, R.string.prefs_device_info, Build.MANUFACTURER + " " + Build.MODEL, v -> about());
        device(R.drawable.ic_settings, VIOLET, R.string.android_settings, Settings.ACTION_SETTINGS);
        link(R.drawable.ic_novaos_restart, GREEN, R.string.restart, getString(R.string.restart_sub), v ->
                confirm(R.string.prefs_restart, R.string.restart, () -> startActivity(
                        new Intent(this, BootActivity.class).putExtra(BootActivity.EXTRA_RESTART, true))));
        link(R.drawable.ic_refresh, PINK, R.string.reset_favorites, null, v ->
                confirm(R.string.style_confirm, R.string.reset_favorites, () -> {
                    Favorites.clear(this);
                    Toast.makeText(this, R.string.done, Toast.LENGTH_SHORT).show();
                }));
        filter(search.getText().toString());
    }

    private void filter(String query) {
        if (metrics == null) return;
        int found = 0;
        for (LinearLayout box : groups) {
            String title = (String) box.getTag();
            int matches = 0;
            for (int i = 0; i < box.getChildCount(); i++) {
                View row = box.getChildAt(i);
                boolean show = Search.matches(query, title, (String) row.getTag());
                row.setVisibility(show ? View.VISIBLE : View.GONE);
                if (show) matches++;
            }
            int visibility = matches > 0 ? View.VISIBLE : View.GONE;
            box.setVisibility(visibility);
            if (!title.isEmpty()) content.getChildAt(content.indexOfChild(box) - 1).setVisibility(visibility);
            found += matches;
        }
        int shown = 0;
        for (int i = 0; i < metrics.getChildCount(); i++) {
            View v = metrics.getChildAt(i);
            boolean match = Search.matches(query, (String) v.getTag());
            v.setVisibility(match ? View.VISIBLE : View.GONE);
            if (match) shown++;
        }
        metrics.setVisibility(shown == 0 ? View.GONE : View.VISIBLE);
        Page.status(this, found + shown == 0 ? getString(R.string.filter_empty) : null);
    }

    private int dp(float value) { return Ui.dp(this, value); }

    private void section(int title) {
        if (title != 0) {
            TextView heading = Ui.section(this, title);
            heading.setTextColor(HomeStyle.accent(this));
            heading.setTextSize(15);
            content.addView(heading);
        }
        group = new LinearLayout(this);
        group.setOrientation(LinearLayout.VERTICAL);
        group.setBackgroundResource(R.drawable.card_bg);
        group.setTag(title == 0 ? "" : getString(title));
        groups.add(group);
        content.addView(group, new LinearLayout.LayoutParams(FILL, WRAP));
    }

    private View device(int icon, int color, int title, String action) {
        return link(icon, color, title, null, v -> Launch.settings(this, action));
    }

    private View link(int icon, int color, int title, String summary, View.OnClickListener tap) {
        return item(icon, color, getString(title), summary, tap);
    }

    private LinearLayout item(int icon, int color, String title, String summary, View.OnClickListener tap) {
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(dp(13), dp(12), dp(14), dp(12));
        row.setBackgroundResource(android.R.drawable.list_selector_background);
        row.setTag(title + " " + (summary == null ? "" : summary));
        ImageView symbol = new ImageView(this);
        symbol.setImageResource(icon);
        symbol.setColorFilter(color);
        symbol.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        GradientDrawable tile = new GradientDrawable();
        tile.setColor((color & 0xFFFFFF) | 0x22000000);
        tile.setCornerRadius(dp(12));
        symbol.setBackground(tile);
        symbol.setPadding(dp(7), dp(7), dp(7), dp(7));
        row.addView(symbol, new LinearLayout.LayoutParams(dp(36), dp(36)));
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(dp(12), 0, dp(6), 0);
        texts.addView(Ui.text(this, title, 15, Color.WHITE, true));
        if (summary != null) {
            TextView sub = Ui.text(this, summary, 13, getColor(R.color.text_muted), false);
            sub.setMaxLines(2);
            sub.setEllipsize(TextUtils.TruncateAt.END);
            texts.addView(sub);
        }
        row.addView(texts, new LinearLayout.LayoutParams(0, WRAP, 1));
        if (tap != null) {
            TextView arrow = Ui.text(this, "›", 24, 0xABCDD9F6, false);
            arrow.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            row.addView(arrow);
            row.setOnClickListener(tap);
            row.setFocusable(true);
        }
        group.addView(row, new LinearLayout.LayoutParams(FILL, WRAP));
        return row;
    }

    private void toggle(int icon, int color, int title, String key) {
        addSwitch(icon, color, title, HomeStyle.prefs(this).getBoolean(key, true),
                on -> HomeStyle.prefs(this).edit().putBoolean(key, on).apply());
    }

    private void addSwitch(int icon, int color, int title, boolean enabled, java.util.function.Consumer<Boolean> change) {
        LinearLayout row = item(icon, color, getString(title), null, null);
        Switch sw = new Switch(this);
        sw.setChecked(enabled);
        sw.setContentDescription(getString(title));
        sw.setOnCheckedChangeListener((v, on) -> change.accept(on));
        row.addView(sw);
        row.setOnClickListener(v -> sw.toggle());
    }

    private void metric(int title, String value, float fraction, String action, int color) {
        LinearLayout panel = new LinearLayout(this);
        panel.setGravity(Gravity.CENTER_VERTICAL);
        panel.setPadding(dp(12), dp(14), dp(8), dp(14));
        panel.setBackgroundResource(R.drawable.card_bg);
        panel.setTag(getString(title == R.string.qs_battery ? R.string.prefs_energy : R.string.prefs_disk));
        panel.setOnClickListener(v -> Launch.settings(this, action));
        FrameLayout gauge = new FrameLayout(this);
        RingView ring = new RingView(this);
        ring.setStroke(3);
        ring.set(Math.max(0, fraction));
        gauge.addView(ring);
        ImageView icon = new ImageView(this);
        icon.setImageResource(title == R.string.qs_battery ? R.drawable.ic_battery : R.drawable.ic_storage);
        icon.setColorFilter(color);
        gauge.addView(icon, new FrameLayout.LayoutParams(dp(20), dp(20), Gravity.CENTER));
        panel.addView(gauge, new LinearLayout.LayoutParams(dp(38), dp(38)));
        LinearLayout lines = new LinearLayout(this);
        lines.setOrientation(LinearLayout.VERTICAL);
        lines.setPadding(dp(9), 0, 0, 0);
        lines.addView(Ui.text(this, getString(title), 13, color, true));
        lines.addView(Ui.text(this, value, 13, Color.WHITE, true));
        panel.addView(lines, new LinearLayout.LayoutParams(0, WRAP, 1));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, WRAP, 1);
        if (metrics.getChildCount() != 0) lp.leftMargin = dp(8);
        metrics.addView(panel, lp);
    }

    private String[] gestures() {
        return new String[] {getString(R.string.prefs_notifications), getString(R.string.search_apps),
                getString(R.string.qs_settings), getString(R.string.prefs_none)};
    }

    private void chooseGesture() {
        new AlertDialog.Builder(this).setTitle(R.string.prefs_down)
                .setSingleChoiceItems(gestures(), HomeStyle.swipe(this), (dialog, selected) -> {
                    HomeStyle.prefs(this).edit().putInt(HomeStyle.SWIPE, selected).apply();
                    dialog.dismiss();
                    render();
                }).setNegativeButton(R.string.cancel, null).show();
    }

    private void open(Class<?> type) { startActivity(new Intent(this, type)); }

    private void confirm(int message, int button, Runnable action) {
        new AlertDialog.Builder(this).setMessage(message).setPositiveButton(button, (d, w) -> action.run())
                .setNegativeButton(R.string.cancel, null).show();
    }

    private void appDetails() {
        try {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
        } catch (ActivityNotFoundException | SecurityException e) {
            Launch.settings(this, Settings.ACTION_APPLICATION_SETTINGS);
        }
    }

    private void notifications() {
        if (Build.VERSION.SDK_INT >= 26) {
            try {
                startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
                return;
            } catch (ActivityNotFoundException | SecurityException ignored) {
                // Older phones expose the notification controls under app details.
            }
        }
        appDetails();
    }

    private void about() {
        String text = getString(R.string.about_version, Updates.installedName(this), Build.MANUFACTURER, Build.MODEL, Build.VERSION.RELEASE)
                + "\n" + getString(R.string.prefs_patch) + "  ·  " + UpdateFacts.patch(Build.VERSION.SECURITY_PATCH,
                        java.util.Locale.getDefault().getLanguage().equals("de"))
                + "\n\n" + getString(R.string.about_text) + "\n\n" + getString(R.string.about_privacy);
        new AlertDialog.Builder(this).setTitle(UpdateFacts.title()).setMessage(text)
                .setPositiveButton(R.string.ok, null).show();
    }
}
