package org.novaos.mobile;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.media.MediaScannerConnection;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.Settings;
import android.text.TextUtils;
import android.text.format.DateUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.util.ArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.List;
import java.util.Locale;

/**
 * Nova Dateien: the phone's storage with shortcuts (Downloads, camera, pictures, ...),
 * open and share files with other apps, rename, delete, new folder.
 */
public class FilesActivity extends Activity {
    private static final int PERMISSION = 4;
    private final boolean german = Locale.getDefault().getLanguage().equals("de");
    private LinearLayout content;
    private File root, dir;
    private static final int BATCH = 48;
    private static final int[] SORTS = {R.string.files_sort_name, R.string.files_sort_recent, R.string.files_sort_size};
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final List<Folder.Entry> entries = new ArrayList<>();
    private EditText search;
    private int sort, generation;
    private final Runnable filter = this::render;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        content = Page.setup(this, R.string.app_files, "");
        root = Environment.getExternalStorageDirectory();
        String saved = state != null ? state.getString("dir") : null;
        dir = saved != null ? new File(saved) : root;
        sort = getPreferences(MODE_PRIVATE).getInt("sort", Folder.NAME);
        search = Page.search(this, R.string.files_filter, q -> {
            search.removeCallbacks(filter);
            search.postDelayed(filter, 120);
        });
        if (state != null) search.setText(state.getString("query", ""));
        Ui.fab(this, R.drawable.ic_plus, R.string.files_new_folder, v -> newFolder());
        findViewById(R.id.back).setOnClickListener(v -> onBackPressed());
    }

    @Override
    protected void onResume() {
        super.onResume();
        show();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putString("dir", dir.getPath());
        out.putString("query", search.getText().toString());
    }

    @Override
    public void onBackPressed() {
        if (search.length() > 0) {
            search.setText("");
        } else if (!dir.equals(root) && dir.getParentFile() != null && FileNames.inside(root.getPath(), dir.getParent())) {
            enter(dir.getParentFile());
        } else {
            super.onBackPressed();
        }
    }

    private boolean allowed() {
        if (Build.VERSION.SDK_INT >= 30) return Environment.isExternalStorageManager();
        return checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
    }

    private void ask() {
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:" + getPackageName())));
            } catch (ActivityNotFoundException e) {
                startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
            }
        } else {
            requestPermissions(new String[] {Manifest.permission.READ_EXTERNAL_STORAGE,
                    Manifest.permission.WRITE_EXTERNAL_STORAGE}, PERMISSION);
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        if (code == PERMISSION) show();
    }

    @Override protected void onDestroy() {
        worker.shutdownNow();
        search.removeCallbacks(filter);
        super.onDestroy();
    }

    private void enter(File folder) {
        dir = folder;
        search.setText("");
        findViewById(R.id.scroller).scrollTo(0, 0);
        show();
    }

    private void show() {
        search.removeCallbacks(filter);
        int request = ++generation;
        entries.clear();
        content.removeAllViews();
        boolean access = allowed();
        ((View) search.getParent()).setVisibility(access ? View.VISIBLE : View.GONE);
        if (!access) {
            Page.status(this, getString(R.string.files_permission));
            Button b = Ui.button(this, R.string.grant, v -> ask());
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.topMargin = Ui.dp(this, 12);
            content.addView(b, lp);
            return;
        }
        String rel = dir.getPath().substring(Math.min(dir.getPath().length(), root.getPath().length()));
        ((TextView) findViewById(R.id.page_subtitle)).setText(getString(R.string.files_internal) + rel);
        Page.status(this, "…");
        File folder = dir;
        worker.execute(() -> {
            List<Folder.Entry> files = Folder.read(folder);
            runOnUiThread(() -> {
                if (isDestroyed() || request != generation) return;
                entries.addAll(files);
                Folder.sort(entries, sort);
                render();
            });
        });
    }

    private void render() {
        if (isDestroyed() || !allowed()) return;
        content.removeAllViews();
        String query = search.getText().toString().trim();
        if (dir.equals(root) && query.isEmpty()) content.addView(shortcuts());
        TextView order = Ui.text(this, getString(SORTS[sort]) + "  ▾", 14, HomeStyle.accent(this), true);
        order.setMinHeight(Ui.dp(this, 48));
        order.setGravity(Gravity.CENTER_VERTICAL);
        order.setOnClickListener(v -> {
            String[] labels = {getString(SORTS[0]), getString(SORTS[1]), getString(SORTS[2])};
            new AlertDialog.Builder(this).setTitle(R.string.drawer_sort)
                    .setSingleChoiceItems(labels, sort, (dialog, selected) -> {
                        dialog.dismiss();
                        sort = selected;
                        getPreferences(MODE_PRIVATE).edit().putInt("sort", sort).apply();
                        Folder.sort(entries, sort);
                        render();
                    }).show();
        });
        content.addView(order);
        List<Folder.Entry> hits = new ArrayList<>();
        for (Folder.Entry e : entries) if (query.isEmpty() || Search.matches(query, e.file.getName())) hits.add(e);
        Page.status(this, hits.isEmpty() ? getString(query.isEmpty() ? R.string.files_empty : R.string.filter_empty) : null);
        append(hits, 0);
    }

    private void append(List<Folder.Entry> hits, int start) {
        int end = Math.min(start + BATCH, hits.size());
        for (int i = start; i < end; i++) content.addView(row(hits.get(i)));
        if (end < hits.size()) {
            content.addView(Ui.button(this, R.string.files_more, button -> {
                content.removeView(button);
                append(hits, end);
            }));
        }
    }

    private View shortcuts() {
        HorizontalScrollView hs = new HorizontalScrollView(this);
        hs.setHorizontalScrollBarEnabled(false);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.HORIZONTAL);
        Object[][] places = {
            {Environment.DIRECTORY_DOWNLOADS, R.string.files_downloads},
            {Environment.DIRECTORY_DCIM, R.string.files_dcim},
            {Environment.DIRECTORY_PICTURES, R.string.files_pictures},
            {Environment.DIRECTORY_MOVIES, R.string.files_movies},
            {Environment.DIRECTORY_MUSIC, R.string.files_music},
            {Environment.DIRECTORY_DOCUMENTS, R.string.files_documents},
        };
        for (Object[] pl : places) {
            File target = new File(root, (String) pl[0]);
            TextView chip = Ui.text(this, getString((Integer) pl[1]), 14, Color.WHITE, true);
            chip.setBackgroundResource(R.drawable.pill_bg);
            chip.setPadding(Ui.dp(this, 16), Ui.dp(this, 10), Ui.dp(this, 16), Ui.dp(this, 10));
            chip.setOnClickListener(v -> {
                if (target.isDirectory()) {
                    enter(target);
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.rightMargin = Ui.dp(this, 8);
            l.addView(chip, lp);
        }
        hs.addView(l);
        hs.setPadding(0, Ui.dp(this, 10), 0, Ui.dp(this, 6));
        return hs;
    }

    private View row(Folder.Entry entry) {
        File f = entry.file;
        LinearLayout r = new LinearLayout(this);
        r.setOrientation(LinearLayout.HORIZONTAL);
        r.setGravity(Gravity.CENTER_VERTICAL);
        r.setBackgroundResource(R.drawable.card_bg);
        int p = Ui.dp(this, 12);
        r.setPadding(p, p, p, p);
        ImageView iv = new ImageView(this);
        iv.setImageResource(entry.directory ? R.drawable.ic_folder : R.drawable.ic_file);
        r.addView(iv, new LinearLayout.LayoutParams(Ui.dp(this, 40), Ui.dp(this, 40)));
        if (!entry.directory) preview(iv, f, entry.changed);
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        TextView n = Ui.text(this, f.getName(), 15, Color.WHITE, true);
        n.setSingleLine(true);
        n.setEllipsize(TextUtils.TruncateAt.MIDDLE);
        texts.addView(n);
        String detail = (entry.directory ? "" : UpdateInfo.size(entry.size, german) + "  ·  ")
                + DateUtils.formatDateTime(this, entry.changed, DateUtils.FORMAT_SHOW_DATE | DateUtils.FORMAT_SHOW_TIME);
        TextView info = Ui.text(this, detail, 12, getColor(R.color.text_muted), false);
        texts.addView(info);
        if (entry.directory) {
            worker.execute(() -> {
                String[] kids = f.list();
                if (kids != null) info.post(() -> {
                    if (info.isAttachedToWindow()) info.setText(getResources().getQuantityString(R.plurals.files_items, kids.length, kids.length));
                });
            });
        }
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        tl.leftMargin = Ui.dp(this, 12);
        r.addView(texts, tl);
        r.setClickable(true);
        r.setOnClickListener(v -> {
            if (f.isDirectory()) {
                enter(f);
            } else {
                open(f);
            }
        });
        r.setOnLongClickListener(v -> {
            menu(f);
            return true;
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Ui.dp(this, 6);
        r.setLayoutParams(lp);
        return r;
    }

    private static final java.util.Set<String> PICTURES = new java.util.HashSet<>(java.util.Arrays.asList(
            "jpg", "jpeg", "png", "webp", "gif", "bmp", "heic", "heif"));
    private static final java.util.Set<String> VIDEOS = new java.util.HashSet<>(java.util.Arrays.asList(
            "mp4", "mkv", "webm", "3gp", "mov", "avi"));
    private static final java.util.concurrent.ExecutorService PREVIEWS = java.util.concurrent.Executors.newFixedThreadPool(2);
    private static final android.util.LruCache<String, android.graphics.Bitmap> CACHE =
            new android.util.LruCache<String, android.graphics.Bitmap>(8 << 20) {
                @Override
                protected int sizeOf(String k, android.graphics.Bitmap b) {
                    return b.getByteCount();
                }
            };

    /** Small preview instead of the file symbol for photos and videos. */
    @SuppressWarnings("deprecation")
    private void preview(ImageView iv, File f, long changed) {
        String ext = FileNames.extension(f.getName());
        boolean picture = PICTURES.contains(ext), video = VIDEOS.contains(ext);
        if (!picture && !video) return;
        String key = f.getPath() + ":" + changed;
        iv.setTag(key);
        android.graphics.Bitmap cached = CACHE.get(key);
        if (cached != null) {
            showPreview(iv, cached);
            return;
        }
        int size = Ui.dp(this, 40);
        PREVIEWS.execute(() -> {
            android.graphics.Bitmap b = null;
            try {
                if (picture) {
                    android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                    o.inJustDecodeBounds = true;
                    android.graphics.BitmapFactory.decodeFile(f.getPath(), o);
                    int sample = 1;
                    while (o.outWidth / (sample * 2) >= size * 2 && o.outHeight / (sample * 2) >= size * 2) sample *= 2;
                    android.graphics.BitmapFactory.Options d = new android.graphics.BitmapFactory.Options();
                    d.inSampleSize = sample;
                    b = android.graphics.BitmapFactory.decodeFile(f.getPath(), d);
                } else {
                    b = android.media.ThumbnailUtils.createVideoThumbnail(f.getPath(), MediaStore.Video.Thumbnails.MINI_KIND);
                }
            } catch (RuntimeException | OutOfMemoryError ignored) {
                // no preview: the file symbol stays
            }
            if (b == null) return;
            CACHE.put(key, b);
            android.graphics.Bitmap shown = b;
            runOnUiThread(() -> {
                if (key.equals(iv.getTag())) showPreview(iv, shown);
            });
        });
    }

    private void showPreview(ImageView iv, android.graphics.Bitmap b) {
        android.graphics.drawable.GradientDrawable round = new android.graphics.drawable.GradientDrawable();
        round.setCornerRadius(Ui.dp(this, 9));
        round.setColor(0x33FFFFFF);
        iv.setBackground(round);
        iv.setClipToOutline(true);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        iv.setImageBitmap(b);
    }

    private void open(File f) {
        Intent view = new Intent(Intent.ACTION_VIEW).setDataAndType(NovaFileProvider.uri(f), NovaFileProvider.mime(f))
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(view);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.files_no_app, Toast.LENGTH_SHORT).show();
        }
    }

    private void share(File f) {
        Intent send = new Intent(Intent.ACTION_SEND).setType(NovaFileProvider.mime(f))
                .putExtra(Intent.EXTRA_STREAM, NovaFileProvider.uri(f))
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        startActivity(Intent.createChooser(send, getString(R.string.share)));
    }

    private void menu(File f) {
        List<String> labels = new ArrayList<>();
        List<Runnable> actions = new ArrayList<>();
        if (f.isFile()) {
            labels.add(getString(R.string.open));
            actions.add(() -> open(f));
            labels.add(getString(R.string.share));
            actions.add(() -> share(f));
        }
        labels.add(getString(R.string.rename));
        actions.add(() -> rename(f));
        labels.add(getString(R.string.delete));
        actions.add(() -> new AlertDialog.Builder(this)
                .setMessage(getString(R.string.delete_confirm, f.getName()))
                .setPositiveButton(R.string.delete, (d, w) -> {
                    if (!deleteAll(f)) Toast.makeText(this, R.string.files_failed, Toast.LENGTH_SHORT).show();
                    scan(f);
                    show();
                })
                .setNegativeButton(R.string.cancel, null)
                .show());
        new AlertDialog.Builder(this).setTitle(f.getName())
                .setItems(labels.toArray(new String[0]), (d, which) -> actions.get(which).run()).show();
    }

    private void rename(File f) {
        ask(getString(R.string.rename), f.getName(), name -> {
            File to = new File(f.getParentFile(), name.trim());
            if (to.exists() || !f.renameTo(to)) {
                Toast.makeText(this, R.string.files_failed, Toast.LENGTH_SHORT).show();
            } else {
                scan(f);
                scan(to);
            }
            show();
        });
    }

    private void newFolder() {
        if (!allowed()) return;
        ask(getString(R.string.files_new_folder), "", name -> {
            if (!new File(dir, name.trim()).mkdir()) Toast.makeText(this, R.string.files_failed, Toast.LENGTH_SHORT).show();
            show();
        });
    }

    private interface NameAction {
        void run(String name);
    }

    private void ask(String title, String start, NameAction action) {
        EditText e = new EditText(this);
        e.setSingleLine(true);
        e.setText(start);
        e.setHint(R.string.files_name);
        e.setSelection(start.contains(".") && start.lastIndexOf('.') > 0 ? start.lastIndexOf('.') : start.length());
        FrameLayout box = new FrameLayout(this);
        box.setPadding(Ui.dp(this, 22), Ui.dp(this, 8), Ui.dp(this, 22), 0);
        box.addView(e);
        new AlertDialog.Builder(this).setTitle(title).setView(box)
                .setPositiveButton(R.string.ok, (d, w) -> {
                    String name = e.getText().toString();
                    if (FileNames.valid(name)) action.run(name);
                    else Toast.makeText(this, R.string.files_failed, Toast.LENGTH_SHORT).show();
                })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    private static boolean deleteAll(File f) {
        File[] kids = f.isDirectory() ? f.listFiles() : null;
        boolean ok = true;
        if (kids != null) for (File k : kids) ok &= deleteAll(k);
        return f.delete() && ok;
    }

    /** Tells the media library about the change (gallery, music apps). */
    private void scan(File f) {
        MediaScannerConnection.scanFile(getApplicationContext(), new String[] {f.getPath()}, null, null);
    }

}
