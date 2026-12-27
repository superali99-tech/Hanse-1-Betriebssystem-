package org.novaos.mobile;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.List;
import java.util.Locale;

/**
 * The weather widget: Open-Meteo for a chosen city, the device location or the city Nova
 * was last asked about), the place name from Photon. Kept for 30 minutes.
 */
final class HomeWeather {
    static final long FRESH_MS = 30 * 60_000;

    static final class Data {
        double temp, max, min;
        int code;
        String place = "";
        long time;
    }

    private HomeWeather() {}

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("home_weather", Context.MODE_PRIVATE);
    }

    static Data cached(Context c) {
        SharedPreferences p = prefs(c);
        if (!p.contains("time")) return null;
        Data d = new Data();
        d.temp = p.getFloat("temp", 0);
        d.max = p.getFloat("max", Float.NaN);
        d.min = p.getFloat("min", Float.NaN);
        d.code = p.getInt("code", 0);
        d.place = p.getString("place", "");
        d.time = p.getLong("time", 0);
        return d;
    }

    static boolean due(Context c) {
        Data d = cached(c);
        return d == null || System.currentTimeMillis() - d.time > FRESH_MS || System.currentTimeMillis() < d.time;
    }

    static String city(Context c) {
        return prefs(c).getString("fixed_city", "");
    }

    static synchronized void useAutomatic(Context c) {
        prefs(c).edit().remove("fixed_city").remove("time").apply();
    }

    /** The user's explicit choice takes precedence over GPS. Empty means automatic. */
    static Weather.Place resolve(Context c, String city, boolean german) throws java.io.IOException {
        if (city.isEmpty()) {
            Fixes.Fix fix = Where.best(c);
            if (fix != null) {
                String place = "";
                try {
                    List<Places.Place> found = Places.parse(Download.text(Places.reverseUrl(new Geo.Point(fix.lat, fix.lon), german)));
                    if (!found.isEmpty()) place = town(found.get(0));
                } catch (Exception ignored) {
                    // Weather works even if the town name is unavailable.
                }
                return new Weather.Place(place, fix.lat, fix.lon);
            }
            city = c.getSharedPreferences("nova", Context.MODE_PRIVATE).getString("city", "");
        }
        return city.isEmpty() ? null : Weather.place(Download.text(Weather.geocodeUrl(city, german)));
    }

    static synchronized void remember(Context c, String city, String place, Weather.Now now) {
        prefs(c).edit().putString("fixed_city", city)
                .putFloat("temp", (float) now.temp).putFloat("max", (float) now.max).putFloat("min", (float) now.min)
                .putInt("code", now.code).putString("place", place).putLong("time", System.currentTimeMillis()).apply();
    }

    /** An in-flight home refresh must not overwrite a newer choice from Nova Weather. */
    static Data fetch(Context c) {
        String city = city(c);
        long started = System.currentTimeMillis();
        try {
            Weather.Place p = resolve(c, city, Locale.getDefault().getLanguage().equals("de"));
            if (p == null) return null;
            Weather.Now now = Weather.now(Download.text(Weather.forecastUrl(p.lat, p.lon)));
            if (now == null) return null;
            synchronized (HomeWeather.class) {
                if (city.equals(city(c)) && prefs(c).getLong("time", 0) <= started) remember(c, city, p.name, now);
                return cached(c);
            }
        } catch (Exception e) {
            return null;
        }
    }

    /** "21033 Mölln" -> "Mölln"; a place without town: its name. */
    static String town(Places.Place p) {
        String t = p.city.replaceFirst("^\\d+\\s*", "").trim();
        return t.isEmpty() ? p.name : t;
    }
}
