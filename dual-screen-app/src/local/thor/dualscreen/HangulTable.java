package local.thor.dualscreen;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;

/** How each Hangul syllable sounds: choose a consonant on the left, see it with all 21 vowels on the right. */
final class HangulTable {
    private static final int[] ROWS = {5, 5, 6, 5}; // the 10 basic vowels, then the 11 combined ones
    private static final RectF KEYS = new RectF(40, 40, 290, 900), CELLS = new RectF(310, 40, 1200, 900);
    private static final float GAP = 10;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private int chosen;

    HangulTable() {
        paint.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
        paint.setTextAlign(Paint.Align.CENTER);
    }

    /** One of the 14 keys: two columns, top to bottom. */
    private static RectF key(int i) { return cell(KEYS, i / 7, 2, i % 7, 7); }

    private static RectF cell(RectF r, int column, int columns, int row, int rows) {
        float w = (r.width() + GAP) / columns, h = (r.height() + GAP) / rows;
        return new RectF(r.left + column * w, r.top + row * h, r.left + (column + 1) * w - GAP, r.top + (row + 1) * h - GAP);
    }

    /** True if the tap chose a consonant. */
    boolean tap(float x, float y) {
        for (int i = 0; i < Hangul.CONSONANTS.length(); i++) if (key(i).contains(x, y)) { chosen = i; return true; }
        return false;
    }

    void draw(Canvas c) {
        for (int i = 0; i < Hangul.CONSONANTS.length(); i++) {
            RectF r = key(i);
            box(c, r, i == chosen ? 0xffe8743b : 0xff24584a);
            text(c, Hangul.CONSONANTS.substring(i, i + 1), r.centerX(), r.top + 66, 60, 0xffffffff);
            text(c, Hangul.LABELS[i], r.centerX(), r.bottom - 14, 29, 0xffffffff);
        }
        for (int row = 0, vowel = 0; row < ROWS.length; row++) for (int i = 0; i < ROWS[row]; i++, vowel++) {
            RectF r = cell(CELLS, i, ROWS[row], row, ROWS.length);
            box(c, r, row < 2 ? 0xfffdfbff : 0xffd9f2e6);
            text(c, Hangul.VOWELS.substring(vowel, vowel + 1), r.left + 28, r.top + 42, 34, 0xff6f8a80);
            text(c, Hangul.syllable(chosen, vowel), r.centerX() + 6, r.top + 130, 104, 0xff26262a);
            text(c, Hangul.sound(chosen, vowel), r.centerX(), r.bottom - 20, ROWS[row] == 6 ? 41 : 46, 0xffb8481a);
        }
    }

    private void box(Canvas c, RectF r, int color) { paint.setColor(color); c.drawRoundRect(r, 18, 18, paint); }

    private void text(Canvas c, String s, float x, float y, int size, int color) {
        paint.setColor(color); paint.setTextSize(size); c.drawText(s, x, y, paint);
    }
}
