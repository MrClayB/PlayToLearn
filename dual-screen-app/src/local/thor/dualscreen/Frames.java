package local.thor.dualscreen;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import java.io.IOException;
import java.io.InputStream;

/** The game's own window frames. frames.png is made by ../emerald-french/frames.py:
 *  the frames of the options menu in order, then the box people talk in, then (FireRed) the signpost. */
final class Frames {
    private static final int PIECE = 16, SCALE = 3, INSIDE = 0xffff00ff; // each frame is 3 x 3 pieces: corners, edges that repeat, middle
    private final Bitmap sheet;
    private final int choices;
    private final Paint paint = new Paint(); // no filter: keep the pixels sharp
    private int top; // of the frame in use

    Frames(InputStream in, int choices) throws IOException {
        try (InputStream i = in) { sheet = BitmapFactory.decodeStream(i); }
        if (sheet == null || sheet.getWidth() != 49 || sheet.getHeight() != 48 * (choices + 2)) {
            throw new IOException("Invalid FireRed frames");
        }
        this.choices = choices;
        choose(0, false);
    }

    /** Frame 0 is the game's standard: then the box looks like the one on the top screen. Any other choice is used for everything. */
    void choose(int frame, boolean sign) {
        int row = frame > 0 && frame < choices ? frame : choices + (sign ? 1 : 0);
        top = Math.min(row, sheet.getHeight() / (3 * PIECE) - 1) * 3 * PIECE;
    }

    int colour() { return sheet.getPixel(3 * PIECE, top); }

    /** Text on that colour. */
    int ink() { return Color.luminance(colour()) > 0.4f ? 0xff26262a : 0xffffffff; }

    /** A background that goes with the frame. */
    int dark() {
        int c = colour();
        return Color.rgb(Color.red(c) / 6, Color.green(c) / 6, Color.blue(c) / 6);
    }

    void draw(Canvas c, RectF r, int fill) {
        float p = PIECE * SCALE;
        int side = 3 * PIECE, pixels[] = new int[side * side];
        sheet.getPixels(pixels, 0, side, 0, top, side, side);
        for (int i = 0; i < pixels.length; i++) if (pixels[i] == INSIDE) pixels[i] = fill;
        Bitmap frame = Bitmap.createBitmap(pixels, side, side, Bitmap.Config.ARGB_8888);
        int columns = Math.round(r.width() / p), rows = Math.round(r.height() / p);
        Rect from = new Rect();
        RectF to = new RectF();
        for (int y = 0; y < rows; y++) for (int x = 0; x < columns; x++) {
            int i = x == 0 ? 0 : x == columns - 1 ? 2 : 1, j = y == 0 ? 0 : y == rows - 1 ? 2 : 1;
            from.set(i * PIECE, j * PIECE, (i + 1) * PIECE, (j + 1) * PIECE);
            // whole pixels, or thin gaps show between the pieces
            to.set(Math.round(r.left + r.width() * x / columns), Math.round(r.top + r.height() * y / rows),
                    Math.round(r.left + r.width() * (x + 1) / columns), Math.round(r.top + r.height() * (y + 1) / rows));
            c.drawBitmap(frame, from, to, paint);
        }
    }
}
