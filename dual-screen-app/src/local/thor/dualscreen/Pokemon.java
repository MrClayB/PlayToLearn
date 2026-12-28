package local.thor.dualscreen;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.text.Layout;
import android.text.SpannableString;
import android.text.Spanned;
import android.text.StaticLayout;
import android.text.TextPaint;
import android.text.style.BackgroundColorSpan;
import java.io.IOException;
import java.util.Arrays;

/** Pokemon Emerald in French and FireRed in Korean: the line on the top screen, and below it, after a tap, its Spanish or English, or that of the word tapped.
 *  Packets come from ../emerald-french/core.c, which says which game is running. */
final class Pokemon extends UdpScreen {
    private static final int HEADER = 9, BEFORE = 8; // bytes sent ahead of the text: the first letters may already be typed when the core looks
    private static final int SOUNDS = 0xff4a5568; // the sounds button never changes colour
    private static final int MARK = 0xffffdf5a; // behind the word tapped: one colour, easy to see in every frame
    private static final float W = 1240, H = 1080;
    private static final RectF ORIGINAL = new RectF(40, 40, 1200, 500), ENGLISH = new RectF(40, 540, 1200, 1040);
    private static final RectF KOREAN = new RectF(40, 40, 1200, 455), KOREAN_ENGLISH = new RectF(40, 485, 1200, 900), HANGUL = new RectF(40, 930, 1200, 1040);
    private final HangulTable table = new HangulTable();
    private final TextPaint ink = new TextPaint(Paint.ANTI_ALIAS_FLAG);
    private static final String[] GAMES = {"emerald", "firered"}; // by the number in the packet
    private int game = -1, look = -1; // the network thread's, as are the next three
    private PokemonText text;
    private byte[] last = {}; // last message, and where it begins
    private int from;
    private PokemonText.Message message;
    private int page = -1;
    private Frames frames;
    private String original, english, word; // on screen; word is the translation of the word tapped
    private int[] tapped; // where that word is in the original
    private PokemonText list; // text, for this thread
    private StaticLayout layout; // of the original
    private boolean shown, korean, tableShown;

    Pokemon(Main app) {
        super(app, 51867);
        ink.setTypeface(Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD));
    }

    @Override Runnable packet(byte[] b, int length) {
        if (length < HEADER || b[0] != 'P' || b[1] != 'K' || b[2] != 'F' || b[3] != 'R' || b[4] != 2 || b[5] != 1) return null;
        int position = (b[6] & 255) * 256 + (b[7] & 255), start = HEADER + BEFORE;
        if (length != HEADER && (length <= start || position > length - start)) return null;
        if (b[5] != game) {
            Frames f;
            try {
                text = new PokemonText(app.getAssets().open(GAMES[b[5]] + "/lines.txt"), app.getAssets().open(GAMES[b[5]] + "/words.txt"), b[5] == 1);
                f = new Frames(app.getAssets().open(GAMES[b[5]] + "/frames.png"), b[5] == 1 ? 10 : 20);
            } catch (IOException e) { throw new IllegalStateException("Missing files for " + GAMES[b[5]], e); }
            game = b[5];
            look = -1;
            last = new byte[0];
            message = null;
            boolean k = game == 1;
            PokemonText t = text;
            app.runOnUiThread(() -> { frames = f; list = t; korean = k; tableShown = shown = false; original = english = word = null; invalidate(); });
        }
        if ((b[8] & 255) != look) {
            look = b[8] & 255;
            int l = look;
            app.runOnUiThread(() -> { frames.choose(l & 127, l > 127); invalidate(); });
        }
        if (length == HEADER) return () -> { }; // the game is open and nothing is being typed: keep the last line
        boolean fresh = !Arrays.equals(last, 0, last.length, b, HEADER, length);
        if (fresh) {
            last = Arrays.copyOfRange(b, HEADER, length);
            message = null;
            from = start;
            // the earliest start that fits, or a name at the beginning could lose its first letters
            int first = start;
            // 0xFF ends another text; two spaces are empty memory ahead of this one
            while (first > HEADER && b[first - 1] != (byte) 0xFF && (b[first - 1] != 0 || b[first] != 0)) first--;
            for (int i = first; i <= start && message == null; i++) {
                String s = text.decode(b, i, length), e = s == null || s.trim().isEmpty() ? null : text.find(s);
                if (e != null) { message = new PokemonText.Message(s.trim(), e); from = i; }
            }
            if (message == null) {
                String s = text.decode(b, start, length);
                if (s == null || s.trim().isEmpty()) return () -> { };
                message = new PokemonText.Message(s.trim(), null);
            }
        }
        if (message == null) return () -> { };
        int now = Math.min(PokemonText.page(b, from, start - from + position), message.original.length - 1);
        if (!fresh && now == page) return () -> { };
        page = now;
        String f = message.original[now].trim(), e = message.english(now);
        return () -> { original = f; english = e; word = null; shown = false; invalidate(); };
    }

    @Override void tap(float x, float y) {
        x *= W / getWidth(); y *= H / getHeight();
        if (korean && HANGUL.contains(x, y)) tableShown = !tableShown;
        else if (tableShown) { if (!table.tap(x, y)) return; }
        else if ((korean ? KOREAN_ENGLISH : ENGLISH).contains(x, y)) {
            if (word != null) word = null;
            else shown = !shown;
        } else {
            int[] p = placeAt(x, y);
            if (p == null) return;
            tapped = p;
            word = list.word(original, p);
            shown = false; // a tap below then goes back to the button
        }
        invalidate();
    }

    private int[] placeAt(float x, float y) {
        if (original == null || layout == null) return null;
        RectF r = korean ? KOREAN : ORIGINAL;
        x -= r.left + 60; y -= r.centerY() - layout.getHeight() / 2f;
        int line = layout.getLineForVertical((int) y);
        if (y < 0 || y > layout.getHeight() || x < -20 || x > layout.getLineRight(line) + 20) return null;
        return list.place(original, layout.getOffsetForHorizontal(line, x));
    }

    @Override protected void onDraw(Canvas c) {
        if (frames == null) return;
        c.drawColor(frames.dark());
        c.scale(getWidth() / W, getHeight() / H);
        if (korean) button(c, HANGUL, SOUNDS, 0xffffffff, tableShown ? "Back" : "한글 Sounds", 60);
        if (tableShown) { table.draw(c); return; }
        if (original == null) return;
        SpannableString line = new SpannableString(original);
        if (word != null) line.setSpan(new BackgroundColorSpan(MARK), tapped[0], tapped[1], Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        layout = box(c, korean ? KOREAN : ORIGINAL, line, 64, Layout.Alignment.ALIGN_NORMAL);
        RectF place = korean ? KOREAN_ENGLISH : ENGLISH;
        if (word != null) { box(c, place, word, 96, Layout.Alignment.ALIGN_CENTER); return; }
        if (english == null) return;
        if (shown) box(c, place, english, 64, Layout.Alignment.ALIGN_NORMAL);
        else button(c, place, frames.colour(), frames.ink(), "Translate", 96);
    }

    private void button(Canvas c, RectF r, int fill, int color, String s, int size) {
        ink.setColor(fill);
        c.drawRoundRect(r, 36, 36, ink);
        write(c, r, s, color, size, Layout.Alignment.ALIGN_CENTER);
    }

    private StaticLayout box(Canvas c, RectF r, CharSequence s, int size, Layout.Alignment side) {
        frames.draw(c, r, 0xffffffff);
        return write(c, r, s, 0xff3c3c40, size, side);
    }

    /** Text in the middle of a box, made smaller until it fits. */
    private StaticLayout write(Canvas c, RectF r, CharSequence s, int color, int size, Layout.Alignment side) {
        TextPaint p = new TextPaint(ink); // its own: the layout is measured again when a word is tapped
        p.setColor(color);
        StaticLayout l;
        do {
            p.setTextSize(size);
            l = StaticLayout.Builder.obtain(s, 0, s.length(), p, (int) r.width() - 120).setAlignment(side).setLineSpacing(0, 1.1f).build();
            size -= 4;
        } while (l.getHeight() > r.height() - 60 && size > 20);
        c.save();
        c.translate(r.left + 60, r.centerY() - l.getHeight() / 2f);
        l.draw(c);
        c.restore();
        return l;
    }
}
