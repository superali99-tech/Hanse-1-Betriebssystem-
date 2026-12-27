package org.novaos.mobile;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.text.TextUtils;
import android.text.format.DateUtils;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.List;

/** Search the local notes, create with +, hold to pin or delete. */
public class NotesActivity extends Activity {
    private LinearLayout content;
    private EditText search;
    private NotesDb db;
    private List<NotesDb.Note> notes = java.util.Collections.emptyList();

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        content = Page.setup(this, R.string.app_notes, "");
        db = new NotesDb(this);
        search = Page.search(this, R.string.notes_search, this::filter);
        if (state != null) search.setText(state.getString("query", ""));
        // floating "+" button
        Ui.fab(this, R.drawable.ic_plus, R.string.notes_new, v -> startActivity(new Intent(this, NoteEditActivity.class)));
    }

    @Override
    protected void onResume() {
        super.onResume();
        show();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putString("query", search.getText().toString());
    }

    @Override protected void onDestroy() {
        db.close();
        super.onDestroy();
    }

    private void show() {
        notes = db.all();
        filter(search.getText().toString());
    }

    private void filter(String query) {
        content.removeAllViews();
        for (NotesDb.Note n : notes) {
            if (Search.matches(query, n.title, n.text)) content.addView(card(n));
        }
        Page.status(this, content.getChildCount() != 0 ? null
                : getString(query.trim().isEmpty() ? R.string.notes_empty : R.string.filter_empty));
    }

    private View card(NotesDb.Note n) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackgroundResource(R.drawable.card_bg);
        int p = Ui.dp(this, 16);
        c.setPadding(p, p, p, p);
        String title = n.title.trim().isEmpty() ? getString(R.string.notes_untitled) : n.title.trim();
        if (n.pinned) {
            TextView pin = Ui.text(this, getString(R.string.notes_pinned), 12, HomeStyle.accent(this), true);
            pin.setPadding(0, 0, 0, Ui.dp(this, 6));
            c.addView(pin);
        }
        c.addView(Ui.text(this, title, 16, Color.WHITE, true));
        if (!n.text.trim().isEmpty()) {
            TextView t = Ui.text(this, n.text.trim(), 14, 0xFFDDE1F5, false);
            t.setMaxLines(3);
            t.setEllipsize(TextUtils.TruncateAt.END);
            t.setPadding(0, Ui.dp(this, 4), 0, 0);
            c.addView(t);
        }
        TextView d = Ui.text(this, System.currentTimeMillis() - n.changed < DateUtils.MINUTE_IN_MILLIS
                ? getString(R.string.notes_just_now) : DateUtils.getRelativeTimeSpanString(n.changed), 12, getColor(R.color.text_muted), false);
        d.setPadding(0, Ui.dp(this, 6), 0, 0);
        c.addView(d);
        c.setClickable(true);
        c.setOnClickListener(v -> startActivity(new Intent(this, NoteEditActivity.class).putExtra("id", n.id)));
        c.setOnLongClickListener(v -> {
            String[] options = {getString(n.pinned ? R.string.notes_unpin : R.string.notes_pin), getString(R.string.delete)};
            new AlertDialog.Builder(this).setTitle(title).setItems(options, (dialog, index) -> {
                if (index == 0) {
                    db.pin(n.id, !n.pinned);
                    show();
                    findViewById(R.id.scroller).scrollTo(0, 0);
                } else {
                    new AlertDialog.Builder(this).setMessage(getString(R.string.delete_confirm, title))
                            .setPositiveButton(R.string.delete, (dlg, w) -> {
                                db.delete(n.id);
                                show();
                            }).setNegativeButton(R.string.cancel, null).show();
                }
            }).show();
            return true;
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Ui.dp(this, 10);
        c.setLayoutParams(lp);
        return c;
    }
}
