package org.novaos.mobile;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Nova Store: the Nova apps (part of NovaOS, "Aktualisieren" when the waiting software
 * update changes them) and real apps - free and open-source apps installed directly from
 * F-Droid (Android's installer asks for confirmation), popular apps open in the Google Play
 * Store. Tapping an app opens its details page (StoreDetailActivity).
 */
public class StoreActivity extends Activity implements StoreInstall.Listener {
    private final ExecutorService worker = Executors.newFixedThreadPool(4);
    private final boolean german = Locale.getDefault().getLanguage().equals("de");
    private final Map<String, Long> fdroidCode = new HashMap<>();
    private final Map<String, String> fdroidName = new HashMap<>();
    private final Map<String, StoreApp> apps = new HashMap<>();
    private final Map<String, Entry> entries = new HashMap<>();
    private final List<View> headers = new ArrayList<>();
    private final MarketFilter filter = new MarketFilter();
    private MarketBar bar;
    private LinearLayout subRow;
    private int remaining;
    private boolean failed;

    private static final class Entry {
        final String text;
        final View header;
        final LinearLayout card;
        final ImageButton bookmark;
        final RingView ring;
        final Button action;
        final TextView source;
        final View dot;
        boolean installed, update;

        Entry(String text, View header, LinearLayout card, ImageButton bookmark, RingView ring,
              Button action, TextView source, View dot) {
            this.text = text;
            this.header = header;
            this.card = card;
            this.bookmark = bookmark;
            this.ring = ring;
            this.action = action;
            this.source = source;
            this.dot = dot;
        }
    }

    private Button novaAll;
    private final android.os.Handler ui = new android.os.Handler(android.os.Looper.getMainLooper());
    // the Nova app update runs here in the store: progress every half second while it runs
    private final UpdateEngine.Listener engineListener = () -> runOnUiThread(() -> {
        if (!isDestroyed()) showNovaProgress();
    });
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            showNovaProgress();
            if (UpdateEngine.get(StoreActivity.this).running()) ui.postDelayed(this, 500);
        }
    };
    private TextView none;
    private LinearLayout novaBox;
    private BroadcastReceiver packages;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout content = Page.setup(this, R.string.app_store, "");
        findViewById(R.id.page_subtitle).setVisibility(View.GONE);
        List<StoreApp> list = StoreCatalog.apps(this);
        for (StoreApp a : list) apps.put(a.pkg, a);
        Map<String, List<StoreApp>> sections = StoreApp.sections(list);
        List<String> categories = new ArrayList<>(sections.keySet());
        categories.add(0, "");
        bar = new MarketBar(this, content, filter, categories.toArray(new String[0]), this::filter, this::checkVersions);
        none = Ui.text(this, getString(R.string.search_none), 15, getColor(R.color.text_muted), false);
        none.setPadding(Ui.dp(this, 4), Ui.dp(this, 18), 0, 0);
        none.setVisibility(View.GONE);
        content.addView(none);

        // the Nova apps: at the top when an update changes some of them, otherwise at the end
        novaBox = new LinearLayout(this);
        novaBox.setOrientation(LinearLayout.VERTICAL);
        View novaHeader = Ui.section(this, R.string.store_nova_apps);
        novaBox.addView(novaHeader);
        headers.add(novaHeader);
        subRow = new LinearLayout(this);
        subRow.setGravity(Gravity.CENTER_VERTICAL);
        TextView novaSub = Ui.text(this, getString(R.string.store_nova_sub), 13, getColor(R.color.text_muted), false);
        novaSub.setPadding(Ui.dp(this, 4), 0, Ui.dp(this, 8), Ui.dp(this, 2));
        subRow.addView(novaSub, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        novaAll = actionButton();
        novaAll.setText(R.string.store_update_all);
        novaAll.setOnClickListener(v -> {
            NovaUpdate.start(this, null);
            showNovaProgress();
        });
        subRow.addView(novaAll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, Ui.dp(this, 40)));
        novaBox.addView(subRow);
        for (NovaApps.App n : NovaApps.ALL) {
            ImageView icon = new ImageView(this);
            icon.setImageResource(n.icon);
            Entry item = entry(n.key, novaHeader, icon, getString(n.name), getString(n.text), "NovaOS");
            item.installed = true;
            item.card.setOnClickListener(v -> startActivity(new Intent(this, NovaAppDetailActivity.class)
                    .putExtra(NovaAppDetailActivity.EXTRA_KEY, n.key)));
            novaBox.addView(item.card);
        }
        content.addView(novaBox);

        // Recommended is a filter, so every app needs just one card and one icon request.
        for (Map.Entry<String, List<StoreApp>> sec : sections.entrySet()) {
            if ("empfohlen".equals(sec.getKey())) continue;
            View header = Ui.section(this, StoreCatalog.category(sec.getKey()));
            content.addView(header);
            headers.add(header);
            for (StoreApp a : sec.getValue()) {
                String keywords = getString(StoreCatalog.category(a.category)) + " "
                        + (a.fromFdroid() ? "F-Droid" : "Google Play");
                Entry item = entry(a.pkg, header, StoreCatalog.icon(this, a, 46), a.name, a.text(german), keywords);
                item.card.setOnClickListener(v -> startActivity(new Intent(this, StoreDetailActivity.class)
                        .putExtra(StoreDetailActivity.EXTRA_PKG, a.pkg)));
                item.action.setOnClickListener(v -> act(a));
                content.addView(item.card);
            }
        }
        bar.restore(state);
        NovaAppDetailActivity.addMenu(this, () -> {  // "Neuerungen anzeigen" on/off
            refreshNova();
            for (String pkg : apps.keySet()) refresh(pkg);
        });

        packages = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) {
                Uri d = i.getData();
                if (d != null) refresh(d.getSchemeSpecificPart());
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_PACKAGE_ADDED);
        f.addAction(Intent.ACTION_PACKAGE_REPLACED);
        f.addAction(Intent.ACTION_PACKAGE_REMOVED);
        f.addDataScheme("package");
        registerReceiver(packages, f);
        checkVersions();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        bar.save(out);
        super.onSaveInstanceState(out);
    }

    private void checkVersions() {
        if (remaining > 0) return;
        failed = false;
        remaining = 1;
        worker.execute(() -> {
            Updates.check(getApplicationContext());
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                failed |= Updates.status(this) != Updates.OK;
                remaining--;
                refreshNova();
            });
        });
        for (StoreApp a : apps.values()) {
            if (!a.fromFdroid()) continue;
            remaining++;
            worker.execute(() -> {
                try {
                    String json = Download.text(a.fdroidApi());
                    long code = StoreApp.suggestedCode(json);
                    String name = code > 0 ? StoreApp.versionName(json, code) : "";
                    runOnUiThread(() -> checked(a.pkg, code, name));
                } catch (IOException | RuntimeException e) {
                    runOnUiThread(() -> checked(a.pkg, -1, ""));
                }
            });
        }
        filter();
    }

    private void checked(String pkg, long code, String name) {
        if (isDestroyed()) return;
        remaining--;
        if (code > 0) {
            fdroidCode.put(pkg, code);
            fdroidName.put(pkg, name);
            refresh(pkg);
        } else {
            // Keep the last known version, but do not claim a successful check.
            failed = true;
        }
        if (remaining == 0) filter();
    }

    @Override
    protected void onResume() {
        super.onResume();
        Page.refreshBackground(this);
        Set<String> saved = StoreBookmarks.saved(this);
        for (String key : entries.keySet()) StoreBookmarks.render(entries.get(key).bookmark, saved.contains(key));
        StoreInstall.addListener(this);
        StoreInstall.cleanup(this);
        for (String pkg : apps.keySet()) refresh(pkg);
        refreshNova();
        UpdateEngine.get(this).addListener(engineListener);
        if (UpdateEngine.get(this).running()) ui.post(tick);
    }

    @Override
    protected void onPause() {
        StoreInstall.removeListener(this);
        UpdateEngine.get(this).removeListener(engineListener);
        ui.removeCallbacks(tick);
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(packages);
        worker.shutdownNow();
        super.onDestroy();
    }

    @Override
    public void changed(String pkg, String message) {
        if (isDestroyed()) return;
        if (message != null && !message.isEmpty()) Toast.makeText(this, getString(R.string.store_failed, message), Toast.LENGTH_LONG).show();
        refresh(pkg);
    }

    private void filter() {
        Set<String> saved = StoreBookmarks.saved(this);
        Set<View> used = new HashSet<>();
        int found = 0, pending = 0;
        for (Map.Entry<String, Entry> pair : entries.entrySet()) {
            String key = pair.getKey();
            Entry item = pair.getValue();
            if (item.update) pending++;
            boolean show = filter.matches(apps.get(key), item.text, item.installed, saved.contains(key), item.update);
            item.card.setVisibility(show ? View.VISIBLE : View.GONE);
            if (show) {
                used.add(item.header);
                found++;
            }
        }
        for (View h : headers) h.setVisibility(used.contains(h) ? View.VISIBLE : View.GONE);
        novaBox.setVisibility(used.contains(novaBox.getChildAt(0)) ? View.VISIBLE : View.GONE);
        subRow.setVisibility(filter.query.isEmpty() && filter.tab != MarketFilter.SAVED ? View.VISIBLE : View.GONE);
        boolean empty = found == 0 && !(filter.tab == MarketFilter.UPDATES && filter.query.isEmpty());
        none.setText(filter.tab == MarketFilter.SAVED && saved.isEmpty()
                ? R.string.market_saved_empty : R.string.search_none);
        none.setVisibility(empty ? View.VISIBLE : View.GONE);
        bar.render(found, pending, remaining > 0, failed);
    }

    /** The blue dot of "Neuerungen" next to a name. */
    private View newsDot() {
        View d = new View(this);
        android.graphics.drawable.GradientDrawable g = new android.graphics.drawable.GradientDrawable();
        g.setShape(android.graphics.drawable.GradientDrawable.OVAL);
        g.setColor(0xFF8AB4F8);
        d.setBackground(g);
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(Ui.dp(this, 8), Ui.dp(this, 8));
        dl.leftMargin = Ui.dp(this, 8);
        d.setLayoutParams(dl);
        d.setVisibility(View.GONE);
        return d;
    }

    private void refreshNova() {
        UpdateInfo pending = Updates.pending(this);
        boolean news = AppNews.enabled(this);
        String current = news ? StoreCatalog.raw(this, R.raw.whatsnew) : "";
        long atMillis = news ? Updates.installedAt(this) : 0;
        boolean any = false;
        for (NovaApps.App n : NovaApps.ALL) {
            Entry item = entries.get(n.key);
            item.update = pending != null && pending.apps.contains(n.key);
            any |= item.update;
            boolean dot = news && AppNews.nova(this, n.key, pending, current, atMillis) != null;
            item.dot.setVisibility(dot ? View.VISIBLE : View.GONE);
        }
        ViewGroup content = (ViewGroup) novaBox.getParent();
        int want = any ? content.indexOfChild(none) + 1 : content.getChildCount() - 1;
        if (content.indexOfChild(novaBox) != want) {
            content.removeView(novaBox);
            content.addView(novaBox, any ? content.indexOfChild(none) + 1 : content.getChildCount());
        }
        // the apps with an update first (like "Updates available" in other stores)
        int at = 2;  // after the title and the explanation with "Alle aktualisieren"
        for (int pass = 0; pass < 2; pass++) {
            for (NovaApps.App n : NovaApps.ALL) {
                boolean update = pending != null && pending.apps.contains(n.key);
                if (update != (pass == 0)) continue;
                View r = entries.get(n.key).card;
                if (novaBox.getChildAt(at) == r) {
                    at++;
                    continue;
                }
                novaBox.removeView(r);
                novaBox.addView(r, at++);
            }
        }
        showNovaProgress();
        filter();
    }

    /** Buttons, lines and rings of the Nova apps: "Aktualisieren", the running update, or "Öffnen". */
    private void showNovaProgress() {
        UpdateInfo pending = Updates.pending(this);
        UpdateEngine e = UpdateEngine.get(this);
        int changed = 0;
        for (NovaApps.App n : NovaApps.ALL) {
            Entry item = entries.get(n.key);
            Button b = item.action;
            TextView line = item.source;
            RingView ring = item.ring;
            boolean update = pending != null && pending.apps.contains(n.key);
            boolean busy = update && NovaUpdate.busy(this, n.key);
            if (update) changed++;
            ring.setVisibility(busy ? View.VISIBLE : View.INVISIBLE);
            if (busy) ring.set(NovaUpdate.fraction(e));
            b.setEnabled(!(busy && e.stage() == UpdateEngine.INSTALL));
            b.setText(busy ? (e.paused() ? R.string.update_button_resume : R.string.update_button_pause)
                    : update ? R.string.store_update : R.string.store_open);
            b.setOnClickListener(v -> {
                if (NovaUpdate.busy(this, n.key)) {
                    if (e.paused()) e.resume();
                    else e.pause();
                } else if (update) {
                    NovaUpdate.start(this, n.key);  // right here, with progress at this app
                    ui.removeCallbacks(tick);
                    ui.post(tick);
                } else {
                    startActivity(new Intent(this, n.activity));
                }
                showNovaProgress();
            });
            String error = e.error();
            line.setText(busy ? NovaUpdate.status(this, e)
                    : update && !error.isEmpty() ? error
                    : update ? getString(R.string.store_nova_new, pending.label())
                    : getString(R.string.store_nova_included, Updates.displayName(this)));
        }
        if (novaAll != null) novaAll.setVisibility(changed > 1 && !e.running() ? View.VISIBLE : View.GONE);
    }

    // ------------------------------------------------------------ F-Droid and Play apps

    private int dp(int value) { return Ui.dp(this, value); }

    private Button actionButton() {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setTextColor(0xFF0D1932);
        b.setTextSize(13);
        b.setTypeface(Fonts.bold(this));
        b.setMinWidth(dp(90));
        b.setPadding(dp(14), 0, dp(14), 0);
        b.setBackground(HomeStyle.surface(this, true, 24));
        return b;
    }

    private Entry entry(String key, View header, View icon, String name, String description, String keywords) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(HomeStyle.surface(this, false, 22));
        card.setPadding(dp(12), dp(12), dp(12), dp(12));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(8);
        card.setLayoutParams(lp);
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        FrameLayout box = new FrameLayout(this);
        RingView ring = new RingView(this);
        ring.setStroke(3);
        ring.setVisibility(View.INVISIBLE);
        box.addView(ring);
        box.addView(icon, new FrameLayout.LayoutParams(dp(46), dp(46), Gravity.CENTER));
        row.addView(box, new LinearLayout.LayoutParams(dp(56), dp(56)));
        LinearLayout copy = new LinearLayout(this);
        copy.setOrientation(LinearLayout.VERTICAL);
        copy.setPadding(dp(10), 0, 0, 0);
        LinearLayout title = new LinearLayout(this);
        title.setGravity(Gravity.CENTER_VERTICAL);
        title.addView(Ui.text(this, name, 16, Color.WHITE, true));
        View dot = newsDot();
        title.addView(dot);
        copy.addView(title);
        TextView desc = Ui.text(this, description, 13, getColor(R.color.text_muted), false);
        desc.setMaxLines(2);
        desc.setEllipsize(TextUtils.TruncateAt.END);
        copy.addView(desc);
        row.addView(copy, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        ImageButton bookmark = StoreBookmarks.button(this, key, this::filter);
        row.addView(bookmark);
        card.addView(row);
        LinearLayout footer = new LinearLayout(this);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        footer.setPadding(dp(4), dp(10), 0, 0);
        TextView source = Ui.text(this, "", 12, HomeStyle.accent(this), false);
        source.setPadding(0, 0, dp(6), 0);
        footer.addView(source, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Button action = actionButton();
        footer.addView(action, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(44)));
        card.addView(footer);
        Entry result = new Entry(name + " " + description + " " + keywords, header, card, bookmark, ring, action, source, dot);
        entries.put(key, result);
        return result;
    }

    @SuppressWarnings("deprecation")
    private long installedCode(String pkg) {
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(pkg, 0);
            return Build.VERSION.SDK_INT >= 28 ? pi.getLongVersionCode() : pi.versionCode;
        } catch (PackageManager.NameNotFoundException e) {
            return -1;
        }
    }

    /** Button text: install / update / open / Play Store / progress, and the ring. */
    private void refresh(String pkg) {
        StoreApp a = apps.get(pkg);
        Entry item = entries.get(pkg);
        if (a == null || item == null) return;
        long installed = installedCode(pkg);
        Long latest = fdroidCode.get(pkg);
        StoreInstall.State s = StoreInstall.state(pkg);
        StoreMeta m = StoreCatalog.meta(this, pkg);
        boolean incompatible = m != null && latest != null && m.needsNewerAndroid(latest, Build.VERSION.SDK_INT);
        boolean update = !incompatible && installed >= 0 && a.fromFdroid() && latest != null && latest > installed;
        boolean changed = item.installed != (installed >= 0) || item.update != update;
        item.installed = installed >= 0;
        item.update = update;
        boolean unsupported = incompatible && installed < 0;
        String text;
        if (s != null) text = s.installing || s.checking ? "…" : getString(R.string.store_progress, s.percent());
        else if (update) text = getString(R.string.store_update);
        else if (installed >= 0) text = getString(R.string.store_open);
        else text = getString(a.fromFdroid() ? R.string.store_install : R.string.store_play);
        item.action.setText(text);
        item.action.setEnabled(s == null && !unsupported);
        item.action.setAlpha(unsupported ? .45f : 1f);
        item.ring.setVisibility(s == null ? View.INVISIBLE : View.VISIBLE);
        if (s != null) item.ring.set(s.installing || s.checking || s.total <= 0 ? -1 : s.done / (float) s.total);
        item.dot.setVisibility(item.installed && a.fromFdroid() && AppNews.dot(this, a, latest == null ? -1 : latest) ? View.VISIBLE : View.GONE);
        String name = fdroidName.get(pkg);
        String source = a.fromFdroid() ? "F-Droid" : getString(R.string.store_source_play);
        if (!TextUtils.isEmpty(name)) source += " · " + name;
        if (m != null && m.size > 0) source += " · " + UpdateInfo.size(m.size, german);
        item.source.setText(unsupported ? getString(R.string.market_not_supported) : source);
        if (changed) filter();
    }

    private void act(StoreApp a) {
        long installed = installedCode(a.pkg);
        Long latest = fdroidCode.get(a.pkg);
        if (installed >= 0 && !entries.get(a.pkg).update) {
            Intent open = getPackageManager().getLaunchIntentForPackage(a.pkg);
            if (open != null) startActivity(open);
            return;
        }
        if (!a.fromFdroid()) {
            openPlay(a);
            return;
        }
        StoreMeta meta = StoreCatalog.meta(this, a.pkg);
        if (latest != null && meta != null && meta.needsNewerAndroid(latest, Build.VERSION.SDK_INT)) {
            Toast.makeText(this, R.string.market_not_supported, Toast.LENGTH_LONG).show();
            return;
        }
        if (latest == null) {
            Toast.makeText(this, R.string.store_offline, Toast.LENGTH_LONG).show();
            return;
        }
        if (!Installer.allowedOrAsk(this)) {
            Toast.makeText(this, R.string.update_allow, Toast.LENGTH_LONG).show();
            return;
        }
        StoreInstall.start(this, a, latest);
    }

    private void openPlay(StoreApp a) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + a.pkg)).setPackage("com.android.vending"));
        } catch (android.content.ActivityNotFoundException e) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(a.playUrl())));
            } catch (android.content.ActivityNotFoundException ex) {
                Toast.makeText(this, R.string.not_available, Toast.LENGTH_LONG).show();
            }
        }
    }
}
