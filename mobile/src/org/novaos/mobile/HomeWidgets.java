package org.novaos.mobile;

import android.app.Activity;
import android.content.ContentUris;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.provider.CalendarContract;
import android.text.TextUtils;
import android.text.format.DateFormat;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextClock;
import android.widget.TextView;

import java.util.Calendar;
import java.util.Locale;

/** Clock, calendar, weather and media controls on the first home page. */
final class HomeWidgets {
    static final class Event {
        final String title;
        final long begin;
        final boolean allDay;

        Event(String title, long begin, boolean allDay) {
            this.title = title;
            this.begin = begin;
            this.allDay = allDay;
        }
    }

    private HomeWidgets() {}

    /** Glass: a light, see-through surface with a lighter top and a light rim; tint = a colour shining through. */
    static GradientDrawable glass(Context c, int tint) {
        int top = (0x5C << 24) | (tint & 0xFFFFFF), bottom = (0x2E << 24) | (tint & 0xFFFFFF);
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] {top, bottom});
        g.setCornerRadius(Ui.dp(c, 28));
        g.setStroke(Math.max(1, Ui.dp(c, 1)), 0x47FFFFFF);
        return g;
    }

    private static LinearLayout card(Activity a, int tint) {
        LinearLayout card = new LinearLayout(a);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(glass(a, tint));
        card.setElevation(Ui.dp(a, 4));
        int p = Ui.dp(a, 16);
        card.setPadding(p, Ui.dp(a, 14), p, Ui.dp(a, 14));
        return card;
    }

    private static boolean german() {
        return Locale.getDefault().getLanguage().equals("de");
    }

    static View header(Activity a, Event event, boolean allowed, View.OnClickListener calendar, View.OnClickListener weather, boolean compact) {
        LinearLayout row = new LinearLayout(a);
        row.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout left = new LinearLayout(a);
        left.setOrientation(LinearLayout.VERTICAL);
        left.setGravity(Gravity.CENTER_VERTICAL);
        left.setOnClickListener(calendar);
        TextClock clock = new TextClock(a);
        clock.setFormat12Hour("h:mm");
        clock.setFormat24Hour("HH:mm");
        clock.setTypeface(Fonts.bold(a));
        clock.setTextColor(Color.WHITE);
        clock.setLetterSpacing(-.06f);
        clock.setIncludeFontPadding(false);
        int size = compact ? 40 : Ui.widthDp(a) >= 380 ? 66 : 58;
        clock.setTextSize(size);
        clock.setSingleLine(true);
        if (android.os.Build.VERSION.SDK_INT >= 26) clock.setAutoSizeTextTypeUniformWithConfiguration(
                24, size, 1, android.util.TypedValue.COMPLEX_UNIT_DIP);
        left.addView(clock, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Ui.dp(a, size * 1.24f)));

        TextClock date = new TextClock(a);
        String pattern = DateFormat.getBestDateTimePattern(Locale.getDefault(), compact ? "EEEdMMM" : "EEEEdMMM");
        date.setFormat12Hour(pattern);
        date.setFormat24Hour(pattern);
        date.setTextColor(0xFFF2F6FF);
        date.setTextSize(15);
        date.setTypeface(Fonts.regular(a));
        date.setSingleLine(true);
        date.setEllipsize(TextUtils.TruncateAt.END);
        left.addView(date);
        if (allowed && event != null) {
            String title = event.title.isEmpty() ? a.getString(R.string.cal_untitled) : event.title;
            TextView next = Ui.text(a, when(a, event) + "  ·  " + title, 13, HomeStyle.accent(a), true);
            next.setSingleLine(true);
            next.setEllipsize(TextUtils.TruncateAt.END);
            next.setPadding(0, Ui.dp(a, 4), 0, 0);
            left.addView(next);
        }
        row.addView(left, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1.6f));

        HomeWeather.Data wd = HomeWeather.cached(a);
        LinearLayout right = new LinearLayout(a);
        right.setOrientation(LinearLayout.VERTICAL);
        right.setGravity(Gravity.CENTER);
        right.setBackground(HomeStyle.surface(a, false, 26));
        right.setOnClickListener(weather);
        int pad = Ui.dp(a, 6);
        right.setPadding(pad, pad, pad, pad);
        if (wd != null) {
            TextView temp = Ui.text(a, Weather.symbol(wd.code) + " " + Math.round(wd.temp) + "°", compact ? 20 : 24, Color.WHITE, true);
            temp.setIncludeFontPadding(false);
            right.addView(temp);
            TextView place = Ui.text(a, wd.place.isEmpty() ? a.getString(R.string.weather_here) : wd.place, 14, Color.WHITE, true);
            place.setSingleLine(true);
            place.setEllipsize(TextUtils.TruncateAt.END);
            right.addView(place);
            if (!compact && !Double.isNaN(wd.max) && !Double.isNaN(wd.min)) {
                right.addView(Ui.text(a, a.getString(R.string.home_weather_range, Math.round(wd.max), Math.round(wd.min)), 12, 0xDDE6EEFF, false));
            }
            right.setContentDescription(Weather.sentence(wd.place, new Weather.Now(wd.temp, wd.code, 0, wd.max, wd.min), german()));
        } else {
            android.widget.ImageView sky = new android.widget.ImageView(a);
            sky.setImageResource(R.drawable.ic_weather_home);
            right.addView(sky, new LinearLayout.LayoutParams(Ui.dp(a, 60), Ui.dp(a, compact ? 32 : 46)));
            right.addView(Ui.text(a, a.getString(R.string.style_weather), 14, Color.WHITE, true));
            if (!compact) right.addView(Ui.text(a, a.getString(R.string.weather_pick), 12, HomeStyle.accent(a), false));
        }
        for (int i = 0; i < right.getChildCount(); i++) {
            if (right.getChildAt(i) instanceof TextView) {
                TextView text = (TextView) right.getChildAt(i);
                text.setGravity(Gravity.CENTER);
                text.setSingleLine(true);
                text.setEllipsize(TextUtils.TruncateAt.END);
            }
        }
        row.addView(right, new LinearLayout.LayoutParams(0, Ui.dp(a, compact ? 82 : 114), 1f));
        return row;
    }

    /** "18:30", "Ganztägig", "Morgen, 09:00", "Montag, 09:00". */
    static String when(Context c, Event e) {
        Calendar b = Calendar.getInstance(), today = Calendar.getInstance();
        b.setTimeInMillis(e.begin);
        String time = e.allDay ? c.getString(R.string.cal_allday) : DateFormat.getTimeFormat(c).format(new java.util.Date(e.begin));
        if (b.before(today) || sameDay(b, today)) return time;
        today.add(Calendar.DAY_OF_YEAR, 1);
        if (sameDay(b, today)) return c.getString(R.string.cal_tomorrow, time);
        return android.text.format.DateUtils.formatDateTime(c, e.begin, android.text.format.DateUtils.FORMAT_SHOW_WEEKDAY) + ", " + time;
    }

    private static boolean sameDay(Calendar a, Calendar b) {
        return a.get(Calendar.YEAR) == b.get(Calendar.YEAR) && a.get(Calendar.DAY_OF_YEAR) == b.get(Calendar.DAY_OF_YEAR);
    }

    /** The next appointment of the phone's calendars (today, tomorrow); null without one or without permission. */
    static Event nextEvent(Context c) {
        long now = System.currentTimeMillis();
        Uri.Builder b = CalendarContract.Instances.CONTENT_URI.buildUpon();
        ContentUris.appendId(b, now - 12 * 3600_000L);
        ContentUris.appendId(b, now + 2 * 24 * 3600_000L);
        String[] cols = {CalendarContract.Instances.TITLE, CalendarContract.Instances.BEGIN, CalendarContract.Instances.END, CalendarContract.Instances.ALL_DAY};
        try (Cursor cur = c.getContentResolver().query(b.build(), cols, null, null, CalendarContract.Instances.BEGIN + " ASC")) {
            if (cur == null) return null;
            while (cur.moveToNext()) {
                long end = cur.getLong(2);
                boolean allDay = cur.getInt(3) != 0;
                if (end <= now) continue;
                long begin = cur.getLong(1);
                if (allDay) {
                    // all-day events are stored in UTC midnight: today's counts as today
                    Calendar local = Calendar.getInstance();
                    Calendar utc = Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC"));
                    utc.setTimeInMillis(begin);
                    local.clear();
                    local.set(utc.get(Calendar.YEAR), utc.get(Calendar.MONTH), utc.get(Calendar.DAY_OF_MONTH));
                    begin = local.getTimeInMillis();
                }
                return new Event(cur.getString(0) == null ? "" : cur.getString(0), begin, allDay);
            }
        } catch (RuntimeException e) {
            return null;  // no permission or no calendar
        }
        return null;
    }

    // ------------------------------------------------------------ music

    static View music(Activity a) {
        Music m = Music.get(a);
        MusicCatalog.Track t = m.current();
        LinearLayout card = card(a, 0xB14CD8);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(Ui.dp(a, 14), Ui.dp(a, 8), Ui.dp(a, 8), Ui.dp(a, 8));
        TextView note = Ui.text(a, "♪", 22, Color.WHITE, true);
        note.setGravity(Gravity.CENTER);
        GradientDrawable nb = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[] {0xFFFF5E8A, 0xFF8E6CFF});
        nb.setCornerRadius(Ui.dp(a, 12));
        note.setBackground(nb);
        card.addView(note, new LinearLayout.LayoutParams(Ui.dp(a, 44), Ui.dp(a, 44)));
        LinearLayout texts = new LinearLayout(a);
        texts.setOrientation(LinearLayout.VERTICAL);
        String now = m.nowPlaying();  // the song or show on the radio right now
        TextView title = Ui.text(a, t == null ? "" : !now.isEmpty() ? now : t.title, 15, Color.WHITE, true);
        title.setSingleLine(true);
        title.setEllipsize(TextUtils.TruncateAt.END);
        texts.addView(title);
        TextView artist = Ui.text(a, t == null ? "" : !now.isEmpty() ? t.title : t.artist, 13, 0xCCFFFFFF, false);
        artist.setSingleLine(true);
        artist.setEllipsize(TextUtils.TruncateAt.END);
        texts.addView(artist);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        tl.leftMargin = Ui.dp(a, 12);
        card.addView(texts, tl);
        card.addView(control(a, R.drawable.ic_skip_prev, R.string.music_previous, v -> m.previous()));
        card.addView(control(a, m.playing() ? R.drawable.ic_pause : R.drawable.ic_play_s, m.playing() ? R.string.music_pause : R.string.music_play,
                v -> m.toggle()));
        card.addView(control(a, R.drawable.ic_skip_next, R.string.music_next, v -> m.next()));
        card.setOnClickListener(v -> a.startActivity(new Intent(a, NowPlayingActivity.class)));
        return card;
    }

    private static View control(Activity a, int icon, int label, View.OnClickListener click) {
        android.widget.ImageButton b = new android.widget.ImageButton(a);
        b.setImageResource(icon);
        b.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
        int p = Ui.dp(a, 11);
        b.setPadding(p, p, p, p);
        b.setContentDescription(a.getString(label));
        android.util.TypedValue tv = new android.util.TypedValue();
        a.getTheme().resolveAttribute(android.R.attr.selectableItemBackgroundBorderless, tv, true);
        b.setBackgroundResource(tv.resourceId);
        b.setOnClickListener(click);
        b.setLayoutParams(new LinearLayout.LayoutParams(Ui.dp(a, 44), Ui.dp(a, 44)));
        return b;
    }

}
