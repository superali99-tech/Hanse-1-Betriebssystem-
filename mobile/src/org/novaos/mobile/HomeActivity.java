package org.novaos.mobile;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.novaos.tv.KeyList;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** NovaOS Mobile 2.0. The first page reserves space for the clock and media controls. */
public class HomeActivity extends Activity {
    /** The Nova apps on a new (or just updated to 1.5) home screen, in this order. */
    private static final Class<?>[] DEFAULTS = {ChatActivity.class, MailActivity.class, MapActivity.class, MusicActivity.class,
            NovaActivity.class, StoreActivity.class, CameraActivity.class, GalleryActivity.class,
            TvActivity.class, FilmeActivity.class, FamilyActivity.class, SettingsActivity.class};

    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final ExecutorService launcher = Executors.newSingleThreadExecutor();
    private OrbitBackground wall;
    private int chatCount, mailCount;
    private UpdateInfo pending;
    private boolean loading, scanQueued, refreshQueued;
    private final HeyNova heyNova = new HeyNova(this);  // "Hey Nova" while the home screen is visible
    private final ChatSync.Listener chatListener = () -> {
        runOnUiThread(() -> refresh(false));
    };
    // the background update check (UpdateJob) found or downloaded an update: show it at once
    private final android.content.SharedPreferences.OnSharedPreferenceChangeListener updateListener = (p, key) -> {
        if ("last".equals(key) || "ready_sha".equals(key)) {
            runOnUiThread(() -> refresh(false));
        }
    };
    private Pager pager;
    private Pager.Dots dots;
    private LinearLayout dock, search;
    private TextView updatePill;
    private List<App> apps = new ArrayList<>();
    private String shown;
    private int builtFor;
    private BroadcastReceiver packageReceiver;
    private GestureDetector gestures;
    private boolean bootShown, weatherLoading;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Ui.edgeToEdge(this);
        build();
        gestures = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onFling(MotionEvent e1, MotionEvent e2, float vx, float vy) {
                if (e1 == null || Math.abs(vy) < Math.abs(vx) * 1.5f || Math.abs(vy) < 900) return false;
                float dy = e2.getY() - e1.getY();
                if (dy < -Ui.dp(HomeActivity.this, 60)) {
                    openApps(false);
                    return true;
                }
                if (dy > Ui.dp(HomeActivity.this, 60)) {
                    switch (HomeStyle.swipe(HomeActivity.this)) {
                        case 0: expandNotifications(); break;
                        case 1: openApps(true); break;
                        case 2: startActivity(new Intent(HomeActivity.this, SettingsActivity.class)); break;
                        default: return false;
                    }
                    return true;
                }
                return false;
            }
        });

        packageReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) {
                shown = null;
                loadApps();
            }
        };
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_PACKAGE_ADDED);
        f.addAction(Intent.ACTION_PACKAGE_REMOVED);
        f.addAction(Intent.ACTION_PACKAGE_CHANGED);
        f.addDataScheme("package");
        registerReceiver(packageReceiver, f);
        UpdateJob.schedule(this);  // looks for updates in the background every few hours
        if (!MailStore.accounts(this).isEmpty()) MailSync.MailJob.schedule(this);  // new mails every 15 minutes
        if (Family.child(this)) FamilyService.start(this);  // Nova Family protects this child's phone
        Family.listen(this);  // parents: the children's requests arrive at once
        ChatSync.get(this).start();  // Nova Chat: messages and calls arrive while NovaOS runs
        ChatSync.get(this).addListener(chatListener);
        Updates.prefs(this).registerOnSharedPreferenceChangeListener(updateListener);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (Updates.justUpdated(this) && Updates.prefs(this).getBoolean("quiet", false)) {
            // a Nova app was updated in the Nova Store: no start animation, only a short note
            Updates.markSeen(this);
            Updates.prefs(this).edit().putBoolean("quiet", false).apply();
            android.widget.Toast.makeText(this, R.string.store_apps_updated, android.widget.Toast.LENGTH_LONG).show();
            heyNova.start();
        } else if (Updates.justUpdated(this) && !bootShown) {
            bootShown = true;  // start animation after an update or on the first start
            startActivity(new Intent(this, BootActivity.class));
            overridePendingTransition(android.R.anim.fade_in, android.R.anim.fade_out);
        } else if (Family.state(this).locked) {
            // child's phone locked by the parents: no home screen (the overlay normally covers it)
            startActivity(new Intent(this, LockActivity.class));
        } else if (!SetupActivity.done(this)) {
            startActivity(new Intent(this, SetupActivity.class));  // first start: set up NovaOS
        } else {
            UpdateNotice.askPermission(this);  // Android 13+: allow the update notification
            heyNova.start();
        }
        ChatSync.get(this).start();
        wall.setStyle(HomeStyle.color(this));
        search.setVisibility(HomeStyle.prefs(this).getBoolean(HomeStyle.SEARCH, true) ? View.VISIBLE : View.GONE);
        loadApps();
        if (HomeStyle.prefs(this).getBoolean(HomeStyle.WIDGETS, true)) {
            loadWeather();
            loadCalendar();
        }
        Music.get(this).addListener(musicListener);
        if (MailSync.due(this)) {
            worker.execute(() -> {
                MailSync.checkNew(getApplicationContext());
                runOnUiThread(() -> refresh(false));
            });
        }
        if (Updates.due(this)) worker.execute(() -> Updates.checkAndPrepare(getApplicationContext()));
    }

    // the music widget follows what plays
    private final Music.Listener musicListener = () -> runOnUiThread(() -> {
        if (isDestroyed()) return;
        builtFor = 0;
        buildPages();
    });

    @Override
    protected void onPause() {
        Music.get(this).removeListener(musicListener);
        heyNova.stop();
        super.onPause();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        pager.setPage(0, true);  // home button pressed again: back to the first page
    }

    @Override
    public void onBackPressed() {
        pager.setPage(0, true);  // the home screen does not close
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(packageReceiver);
        ChatSync.get(this).removeListener(chatListener);
        Updates.prefs(this).unregisterOnSharedPreferenceChangeListener(updateListener);
        launcher.shutdownNow();
        worker.shutdownNow();
        super.onDestroy();
    }

    @Override
    public boolean dispatchTouchEvent(MotionEvent ev) {
        if (gestures.onTouchEvent(ev)) {
            MotionEvent cancel = MotionEvent.obtain(ev);
            cancel.setAction(MotionEvent.ACTION_CANCEL);
            super.dispatchTouchEvent(cancel);
            cancel.recycle();
            return true;
        }
        return super.dispatchTouchEvent(ev);
    }

    // ------------------------------------------------------------ the screen

    private void build() {
        FrameLayout root = new FrameLayout(this);
        wall = new OrbitBackground(this, 0);
        root.addView(wall);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        root.addView(col, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            col.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(), insets.getSystemWindowInsetRight(),
                    insets.getSystemWindowInsetBottom());
            return insets.consumeSystemWindowInsets();
        });

        // a waiting software update: a small note at the top
        updatePill = Ui.text(this, "", 14, Color.WHITE, true);
        GradientDrawable pb = new GradientDrawable();
        pb.setColor(0xCC5B6FE0);
        pb.setCornerRadius(Ui.dp(this, 18));
        updatePill.setBackground(pb);
        updatePill.setPadding(Ui.dp(this, 16), Ui.dp(this, 8), Ui.dp(this, 16), Ui.dp(this, 8));
        updatePill.setOnClickListener(v -> startActivity(new Intent(this, UpdateActivity.class)));
        updatePill.setVisibility(View.GONE);
        LinearLayout.LayoutParams ul = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        ul.gravity = Gravity.CENTER_HORIZONTAL;
        ul.topMargin = Ui.dp(this, 10);
        col.addView(updatePill, ul);

        pager = new Pager(this);
        pager.setListener(page -> dots.set(pager.pages(), page));
        col.addView(pager, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        pager.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            int size = (r - l) * 10000 + (b - t);
            if (size != builtFor && r > l && b > t) pager.post(this::buildPages);
        });
        dots = new Pager.Dots(this);
        col.addView(dots, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 22)));

        // search bar: tap = search apps, microphone = Nova
        search = new LinearLayout(this);
        search.setGravity(Gravity.CENTER_VERTICAL);
        if (android.os.Build.VERSION.SDK_INT >= 26) search.setDefaultFocusHighlightEnabled(false);
        search.setBackground(HomeStyle.surface(this, false, 28));
        search.setPadding(Ui.dp(this, 16), 0, Ui.dp(this, 4), 0);
        ImageView lens = new ImageView(this);
        lens.setImageResource(R.drawable.ic_search);
        lens.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        search.addView(lens, new LinearLayout.LayoutParams(Ui.dp(this, 23), Ui.dp(this, 23)));
        TextView hint = Ui.text(this, getString(R.string.search_apps), 15, 0xE6F3F4FF, false);
        LinearLayout.LayoutParams hl = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        hl.leftMargin = Ui.dp(this, 12);
        search.addView(hint, hl);
        ImageView nova = icon(R.drawable.ic_spark, R.string.app_nova);
        nova.setOnClickListener(v -> startActivity(new Intent(this, NovaActivity.class)));
        search.addView(nova, new LinearLayout.LayoutParams(Ui.dp(this, 48), Ui.dp(this, 48)));
        ImageView mic = icon(R.drawable.ic_mic, R.string.nova_listen);
        mic.setOnClickListener(v -> startActivity(new Intent(this, NovaActivity.class).putExtra(NovaActivity.EXTRA_LISTEN, true)));
        search.addView(mic, new LinearLayout.LayoutParams(Ui.dp(this, 48), Ui.dp(this, 48)));
        search.setOnClickListener(v -> openApps(true));
        LinearLayout.LayoutParams sl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 50));
        int side = Math.max(Ui.dp(this, 18), (getResources().getDisplayMetrics().widthPixels - Ui.dp(this, 560)) / 2);
        sl.setMargins(side, Ui.dp(this, 4), side, Ui.dp(this, 12));
        col.addView(search, sl);

        // dock: phone, browser, camera, messages (icons only)
        dock = new LinearLayout(this);
        dock.setGravity(Gravity.CENTER);
        dock.setBackground(HomeStyle.surface(this, false, 32));
        dock.setPadding(Ui.dp(this, 4), Ui.dp(this, 4), Ui.dp(this, 4), Ui.dp(this, 4));
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dl.setMargins(side, 0, side, Ui.dp(this, 8));
        col.addView(dock, dl);
        setContentView(root);
    }

    private ImageView icon(int res, int label) {
        ImageView b = new ImageView(this);
        b.setImageResource(res);
        int p = Ui.dp(this, 11);
        b.setPadding(p, p, p, p);
        b.setContentDescription(getString(label));
        android.util.TypedValue tv = new android.util.TypedValue();
        getTheme().resolveAttribute(android.R.attr.selectableItemBackgroundBorderless, tv, true);
        b.setBackgroundResource(tv.resourceId);
        return b;
    }

    private void openApps(boolean search) {
        startActivity(new Intent(this, AppsActivity.class).putExtra(AppsActivity.EXTRA_SEARCH, search));
    }

    private void loadApps() {
        refresh(true);
    }

    /** Package scans and unread counts must not wait behind network requests or run during layout.
     * Coalesce bursts of sync notifications and reuse the app list for badge-only changes. */
    private void refresh(boolean scan) {
        if (isFinishing() || isDestroyed() || launcher.isShutdown()) return;
        if (loading) {
            scanQueued |= scan;
            refreshQueued = true;
            return;
        }
        loading = true;
        List<App> previous = apps;
        boolean rescan = scan || previous.isEmpty();
        boolean badges = HomeStyle.prefs(this).getBoolean(HomeStyle.BADGES, true);
        launcher.execute(() -> {
            List<App> list = rescan ? Apps.load(getApplicationContext()) : previous;
            int chat = badges ? chatUnread() : 0;
            int mail = badges ? mailUnread() : 0;
            UpdateInfo update = Updates.pending(this);
            StringBuilder sig = new StringBuilder(Favorites.raw(this)).append(HomeStyle.prefs(this).getAll());
            if (update != null) sig.append("|update").append(update.versionCode).append(Updates.readyApk(this, update) != null);
            HomeWeather.Data weather = HomeWeather.cached(this);
            sig.append("|weather").append(weather == null ? 0 : weather.time);
            sig.append("|chat").append(chat).append("|mail").append(mail);
            for (App a : list) sig.append('|').append(a.key()).append(a.label);
            runOnUiThread(() -> {
                if (isDestroyed() || isFinishing()) return;
                loading = false;
                apps = list;
                chatCount = chat;
                mailCount = mail;
                pending = update;
                addDefaults();
                if (!sig.toString().equals(shown)) {
                    shown = sig.toString();
                    rebuild();
                }
                if (refreshQueued) {
                    boolean again = scanQueued;
                    scanQueued = refreshQueued = false;
                    refresh(again);
                }
            });
        });
    }

    /** Once (new phone, or the update to NovaOS 1.5): the Nova apps join the home screen. */
    private void addDefaults() {
        android.content.SharedPreferences p = getSharedPreferences("novaos_mobile", MODE_PRIVATE);
        if (p.getBoolean("home15", false) || apps.isEmpty()) return;
        List<String> favs = Favorites.get(this);
        for (Class<?> cls : DEFAULTS) {
            App a = Apps.own(apps, cls);
            if (a != null && !favs.contains(a.key())) favs.add(a.key());
        }
        Favorites.set(this, favs);
        p.edit().putBoolean("home15", true).apply();
    }

    private void loadWeather() {
        if (weatherLoading || !HomeWeather.due(this)) return;
        weatherLoading = true;
        worker.execute(() -> {
            HomeWeather.Data d = HomeWeather.fetch(getApplicationContext());
            runOnUiThread(() -> {
                weatherLoading = false;
                if (d != null && !isDestroyed()) {
                    builtFor = 0;
                    buildPages();
                }
            });
        });
    }

    private int chatUnread() {
        if (!ChatDb.loggedIn(this)) return 0;
        int n = 0;
        for (ChatDb.RoomRow r : ChatDb.get(this).rooms()) n += Math.max(0, r.unread) + (r.invite ? 1 : 0);
        return n;
    }

    /** Unread mails in the inboxes of all Nova Mail accounts. */
    private int mailUnread() {
        int n = 0;
        for (MailStore.Account a : MailStore.accounts(this)) n += MailStore.get(this).unreadCount(a.id, "INBOX");
        return n;
    }

    private void rebuild() {
        UpdateInfo update = pending != null && !pending.storeOnly ? pending : null;  // only Nova apps: shown in the Nova Store
        if (update != null) {
            boolean ready = Updates.readyApk(this, update) != null;
            updatePill.setText("⟳  " + getString(ready ? R.string.home_update_ready : R.string.home_update_sub, update.label()));
            updatePill.setVisibility(View.VISIBLE);
        } else {
            updatePill.setVisibility(View.GONE);
        }
        builtFor = 0;
        buildPages();
        buildDock();
    }

    /** The red numbers: unread chats and mails, Nova apps an update changes, a waiting update. */
    private int badge(App a) {
        String cls = a.component.getClassName();
        if (!a.packageName().equals(getPackageName()) || !HomeStyle.prefs(this).getBoolean(HomeStyle.BADGES, true)) return 0;
        if (cls.equals(ChatActivity.class.getName())) return chatCount;
        if (cls.equals(MailActivity.class.getName())) return mailCount;
        UpdateInfo u = pending;
        if (u == null) return 0;
        if (cls.equals(StoreActivity.class.getName())) return Math.max(1, u.apps.size());
        if (cls.equals(SettingsActivity.class.getName())) return u.storeOnly ? 0 : -1;
        return 0;
    }

    private void buildPages() {
        int w = pager.getWidth(), h = pager.getHeight();
        if (w == 0 || h == 0 || builtFor == w * 10000 + h) return;
        builtFor = w * 10000 + h;
        float d = getResources().getDisplayMetrics().density;
        android.content.SharedPreferences prefs = HomeStyle.prefs(this);
        boolean dense = prefs.getBoolean(HomeStyle.DENSE, false);
        boolean labels = prefs.getBoolean(HomeStyle.LABELS, true);
        boolean music = prefs.getBoolean(HomeStyle.PLAYER, true) && Music.get(this).current() != null;
        HomeGrid grid = new HomeGrid((int) (w / d), (int) (h / d), dense, labels,
                prefs.getBoolean(HomeStyle.WIDGETS, true), music, getResources().getConfiguration().fontScale);
        Set<String> installed = new HashSet<>();
        for (App a : apps) installed.add(a.key());
        List<App> home = new ArrayList<>();
        for (String k : KeyList.retain(Favorites.get(this), installed)) home.add(Apps.find(apps, k));
        int keep = pager.page();
        pager.removeAllViews();
        FrameLayout first = page();
        int side = Math.max(Ui.dp(this, 22), (w - Ui.dp(this, 560)) / 2);
        if (grid.header > 0) {
            View header = HomeWidgets.header(this, nextEvent, calendarAllowed(), v -> openCalendar(),
                    v -> startActivity(new Intent(this, WeatherActivity.class)),
                    grid.header < 145 || getResources().getConfiguration().fontScale > 1.25f);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w - side * 2, Ui.dp(this, grid.header));
            lp.leftMargin = side;
            first.addView(header, lp);
        }
        if (grid.player > 0) {
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w - side * 2, Ui.dp(this, grid.player - 10));
            lp.leftMargin = side;
            lp.topMargin = Ui.dp(this, grid.header + 4);
            first.addView(HomeWidgets.music(this), lp);
        }
        int index = placeApps(first, grid, home, 0, w, h, labels);
        pager.addView(first);
        HomeGrid next = new HomeGrid((int) (w / d), (int) (h / d), dense, labels, false, false,
                getResources().getConfiguration().fontScale);
        while (index < home.size()) {
            FrameLayout more = page();
            index = placeApps(more, next, home, index, w, h, labels);
            pager.addView(more);
        }
        pager.setPage(Math.min(keep, pager.pages() - 1), false);
        dots.set(pager.pages(), pager.page());
    }

    private int placeApps(FrameLayout page, HomeGrid grid, List<App> items, int start, int w, int h, boolean labels) {
        int top = Ui.dp(this, grid.header + grid.player);
        int side = Math.max(Ui.dp(this, 5), (w - grid.columns * Ui.dp(this, 120)) / 2);
        int cw = (w - 2 * side) / grid.columns, ch = (h - top) / grid.rows;
        int n = Math.min(grid.capacity(), items.size() - start);
        for (int i = 0; i < n; i++) {
            App app = items.get(start + i);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(cw, ch);
            lp.leftMargin = side + i % grid.columns * cw;
            lp.topMargin = top + i / grid.columns * ch;
            View cell = appView(app, labels, badge(app));
            page.addView(cell, lp);
        }
        return start + n;
    }

    // ------------------------------------------------------------ calendar widget

    private HomeWidgets.Event nextEvent;
    private static final int CALENDAR = 51;

    private boolean calendarAllowed() {
        return checkSelfPermission(android.Manifest.permission.READ_CALENDAR) == android.content.pm.PackageManager.PERMISSION_GRANTED;
    }

    /** Tap on the calendar: first the permission for the appointments, then the phone's calendar. */
    private void openCalendar() {
        if (!calendarAllowed() && !getSharedPreferences("novaos_mobile", MODE_PRIVATE).getBoolean("asked_calendar", false)) {
            getSharedPreferences("novaos_mobile", MODE_PRIVATE).edit().putBoolean("asked_calendar", true).apply();
            requestPermissions(new String[] {android.Manifest.permission.READ_CALENDAR}, CALENDAR);
            return;
        }
        try {
            startActivity(Intent.makeMainSelectorActivity(Intent.ACTION_MAIN, Intent.CATEGORY_APP_CALENDAR)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (RuntimeException e) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("content://com.android.calendar/time/" + System.currentTimeMillis())));
            } catch (RuntimeException e2) {
                android.widget.Toast.makeText(this, R.string.cal_no_app, android.widget.Toast.LENGTH_LONG).show();
            }
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] grants) {
        if (code == CALENDAR) loadCalendar();
    }

    private void loadCalendar() {
        if (!calendarAllowed()) {
            if (nextEvent != null) {
                nextEvent = null;
                builtFor = 0;
                buildPages();
            }
            return;
        }
        worker.execute(() -> {
            HomeWidgets.Event e = HomeWidgets.nextEvent(getApplicationContext());
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                if (nextEvent == null && e == null) return;
                nextEvent = e;
                builtFor = 0;
                buildPages();
            });
        });
    }

    private FrameLayout page() {
        FrameLayout page = new FrameLayout(this);
        // hold an empty spot: NovaOS settings (wallpaper, home screen)
        page.setOnLongClickListener(v -> {
            startActivity(new Intent(this, SettingsActivity.class));
            return true;
        });
        return page;
    }

    private View appView(App a, boolean label, int badge) {
        LinearLayout cell = Ui.appCell(this, a, label, badge);
        cell.setOnClickListener(v -> Launch.app(this, a, v));
        cell.setOnLongClickListener(v -> {
            AppMenu.show(this, a, () -> {
                shown = null;
                refresh(false);
            });
            return true;
        });
        return cell;
    }

    /** Dock: phone, browser, camera, messages - the phone's default apps (Nova Kamera without one). */
    private void buildDock() {
        dock.removeAllViews();
        App camera = Apps.defaultFor(this, apps, new Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA));
        App[] slots = {
            Apps.defaultFor(this, apps, new Intent(Intent.ACTION_DIAL)),
            Apps.defaultFor(this, apps, new Intent(Intent.ACTION_VIEW, Uri.parse("https://"))),
            camera != null ? camera : Apps.own(apps, CameraActivity.class),
            Apps.defaultFor(this, apps, new Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:"))),
        };
        for (int i = 0; i < slots.length; i++) {
            if (i == 2) {
                ImageView drawer = icon(R.drawable.ic_apps, R.string.all_apps);
                drawer.setPadding(Ui.dp(this, 6), Ui.dp(this, 6), Ui.dp(this, 6), Ui.dp(this, 6));
                drawer.setOnClickListener(v -> openApps(false));
                drawer.setOnLongClickListener(v -> {
                    startActivity(new Intent(this, AppearanceActivity.class));
                    return true;
                });
                dock.addView(drawer, new LinearLayout.LayoutParams(0, Ui.dp(this, 52), 1));
            }
            int slot = i;
            App custom = Apps.find(apps, HomeStyle.prefs(this).getString(HomeStyle.DOCK + i, ""));
            App app = custom != null ? custom : slots[i];
            View item;
            if (app == null) {
                item = icon(R.drawable.ic_plus, R.string.style_override);
                item.setContentDescription(getString(R.string.style_slot, slot + 1));
                item.setOnClickListener(v -> chooseDock(slot));
            } else {
                item = appView(app, false, 0);
            }
            item.setOnLongClickListener(v -> {
                chooseDock(slot);
                return true;
            });
            dock.addView(item, new LinearLayout.LayoutParams(0, Ui.dp(this, 56), 1));
        }
    }

    private void chooseDock(int slot) {
        List<App> choices = apps;
        String[] labels = new String[choices.size() + 1];
        labels[0] = getString(R.string.style_default);
        String key = HomeStyle.DOCK + slot;
        String current = HomeStyle.prefs(this).getString(key, "");
        int selected = 0;
        for (int i = 0; i < choices.size(); i++) {
            App app = choices.get(i);
            labels[i + 1] = app.label;
            if (app.key().equals(current)) selected = i + 1;
        }
        new android.app.AlertDialog.Builder(this).setTitle(R.string.style_override)
                .setSingleChoiceItems(labels, selected, (dialog, position) -> {
                    HomeStyle.prefs(this).edit().putString(key, position == 0 ? "" : choices.get(position - 1).key()).apply();
                    buildDock();
                    dialog.dismiss();
                }).setNegativeButton(R.string.cancel, null).show();
    }

    // ------------------------------------------------------------ system

    @SuppressLint("WrongConstant")
    private void expandNotifications() {
        try {
            Object sb = getSystemService("statusbar");
            Class.forName("android.app.StatusBarManager").getMethod("expandNotificationsPanel").invoke(sb);
        } catch (Exception | LinkageError e) {
            // not allowed on this phone: nothing happens
        }
    }
}
