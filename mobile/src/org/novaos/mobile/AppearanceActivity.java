package org.novaos.mobile;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Outline;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

/** Changes are local and take effect immediately, including on return to a running launcher. */
public class AppearanceActivity extends Activity {
    private SharedPreferences prefs;
    private LinearLayout content;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = HomeStyle.prefs(this);
        content = Page.setup(this, R.string.style_title, UpdateFacts.title());
        render();
    }

    private void render() {
        content.removeAllViews();
        content.addView(Ui.section(this, R.string.style_wallpaper));
        LinearLayout colors = new LinearLayout(this);
        content.addView(colors);
        for (int i = 0; i < HomeStyle.NAMES.length; i++) {
            int index = i;
            LinearLayout tile = new LinearLayout(this);
            tile.setOrientation(LinearLayout.VERTICAL);
            boolean selected = i == HomeStyle.color(this);
            tile.setBackground(HomeStyle.surface(this, selected, 18));
            tile.setSelected(selected);
            tile.setFocusable(true);
            int pad = Ui.dp(this, 3);
            tile.setPadding(pad, pad, pad, pad);
            OrbitBackground preview = new OrbitBackground(this, 0);
            preview.setStyle(i);
            preview.setOutlineProvider(new ViewOutlineProvider() {
                @Override public void getOutline(View v, Outline outline) {
                    outline.setRoundRect(0, 0, v.getWidth(), v.getHeight(), Ui.dp(v.getContext(), 16));
                }
            });
            preview.setClipToOutline(true);
            tile.addView(preview, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(this, 130)));
            TextView label = Ui.text(this, getString(HomeStyle.NAMES[i]), 13, selected ? 0xFF0A1223 : Color.WHITE, true);
            label.setGravity(Gravity.CENTER);
            label.setPadding(0, Ui.dp(this, 8), 0, Ui.dp(this, 8));
            tile.addView(label);
            tile.setOnClickListener(v -> {
                prefs.edit().putInt(HomeStyle.COLOR, index).apply();
                Page.refreshBackground(this);
                render();
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
            if (i > 0) lp.leftMargin = Ui.dp(this, 8);
            colors.addView(tile, lp);
        }
        content.addView(Ui.section(this, R.string.style_grid));
        toggle(HomeStyle.DENSE, R.string.style_dense, false);
        toggle(HomeStyle.LABELS, R.string.style_labels, true);
        toggle(HomeStyle.WIDGETS, R.string.style_widgets, true);
        toggle(HomeStyle.BADGES, R.string.style_badges, true);
        content.addView(Ui.section(this, R.string.style_dock));
        TextView hint = Ui.text(this, getString(R.string.style_dock_hint), 14, getColor(R.color.text_muted), false);
        hint.setPadding(0, 0, 0, Ui.dp(this, 12));
        content.addView(hint);
        content.addView(Ui.button(this, R.string.style_reset, v -> {
            SharedPreferences.Editor e = prefs.edit();
            for (int slot = 0; slot < 4; slot++) e.remove(HomeStyle.DOCK + slot);
            e.apply();
            Toast.makeText(this, R.string.done, Toast.LENGTH_SHORT).show();
        }));
    }

    private void toggle(String key, int title, boolean initial) {
        Switch s = new Switch(this);
        s.setText(title);
        s.setTypeface(Fonts.regular(this));
        s.setTextSize(15);
        s.setTextColor(Color.WHITE);
        s.setSwitchPadding(Ui.dp(this, 12));
        int p = Ui.dp(this, 16);
        s.setPadding(p, p, p, p);
        s.setBackgroundResource(R.drawable.card_bg);
        s.setChecked(prefs.getBoolean(key, initial));
        s.setOnCheckedChangeListener((v, checked) -> prefs.edit().putBoolean(key, checked).apply());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = Ui.dp(this, 6);
        content.addView(s, lp);
    }
}
