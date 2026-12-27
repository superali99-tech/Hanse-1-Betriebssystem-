package org.novaos.mobile;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.view.View;

/** Static, resolution-independent wallpaper. The same artwork fits the preview tiles and tablets. */
final class OrbitBackground extends View {
    private static final int[][] PALETTES = {
        {0xFF070D23, 0xFF373479, 0xFF5A48DC, 0xFF4F94FF, 0xFF88F3FF, 0xFFDC94FF},
        {0xFF210D29, 0xFF652856, 0xFFBB386E, 0xFFFF7948, 0xFFFFDC86, 0xFFFC9CB5},
        {0xFF021723, 0xFF094052, 0xFF066D78, 0xFF00A693, 0xFF89FBE3, 0xFF87B6FF}
    };
    private final Paint brush = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.DITHER_FLAG);
    private final int dim;
    private int style;

    OrbitBackground(Context c, int dim) {
        super(c);
        this.dim = dim;
        style = HomeStyle.color(c);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    void setStyle(int value) {
        if (style != value) {
            style = value;
            invalidate();
        }
    }

    @Override protected void onDraw(Canvas canvas) {
        float w = getWidth(), h = getHeight();
        int[] p = PALETTES[style];
        brush.setShader(new LinearGradient(0, 0, w * .35f, h, new int[] {p[0], p[1], p[0]}, null, Shader.TileMode.CLAMP));
        canvas.drawRect(0, 0, w, h, brush);
        // Reflected light on three curved surfaces, with a bright, narrow rim.
        float scale = Math.max(.68f * h, w);
        arc(canvas, w * .15f, h * .06f, scale, -35, 1.08f, .29f, p[5], p[2], p[1]);
        arc(canvas, w * .61f, h * .45f, scale, -48, 1.13f, .21f, p[4], p[3], p[2]);
        arc(canvas, w * .20f, h * .80f, scale, -27, 1.30f, .30f, p[5], p[2], p[1]);
        brush.setShader(new LinearGradient(0, 0, 0, h, new int[] {0x50000012, 0x09000012, 0x76000016},
                new float[] {0, .28f, 1}, Shader.TileMode.CLAMP));
        canvas.drawRect(0, 0, w, h, brush);
        if (dim > 0) canvas.drawColor((dim << 24) | 0x080D1C);
    }

    private void arc(Canvas c, float x, float y, float s, float angle, float rx, float ry, int rim, int light, int shade) {
        c.save();
        c.translate(x, y);
        c.rotate(angle);
        c.scale(s * rx, s * ry);
        brush.setShader(new RadialGradient(0, 0, 1.46f, new int[] {
                0x00000000, shade, light, rim, 0xC0000000 | (light & 0xFFFFFF), light & 0xFFFFFF},
                new float[] {0, .49f, .65f, .681f, .686f, 1}, Shader.TileMode.CLAMP));
        c.drawCircle(0, 0, 1.46f, brush);
        brush.setShader(new LinearGradient(-1, .32f, .77f, -.34f,
                new int[] {0x00000000, 0xEE060C29, 0x12091024}, null, Shader.TileMode.CLAMP));
        c.drawCircle(0, 0, .99f, brush);
        c.restore();
    }
}
