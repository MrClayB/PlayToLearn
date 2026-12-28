package local.thor.dualscreen;

import android.app.Activity;
import android.app.ActivityOptions;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.Display;
import android.view.Gravity;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.Toast;
import android.widget.TextView;

/** The one bottom-screen app. Every game's feed is open at once, and the game that is sending gets the screen. */
public class Main extends Activity {
    private static final long QUIET = 2000; // ms without data before another game may take the screen
    private static final long GONE = 10000; // ms without data: the game was closed, go black (it comes back with the next data)
    private static final int IMPORT_PACK = 1;
    private GameScreen[] games;
    private boolean ready;
    private GameScreen current; // null: no game heard yet, plain black
    private FrameLayout frame;
    private final Runnable clear = this::showWaiting;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getDecorView().setSystemUiVisibility(5894); // immersive full screen
        frame = new FrameLayout(this);
        frame.setBackgroundColor(0xff000000);
        setContentView(frame);
        games = new GameScreen[] {new Pokemon(this)};
        ready = DataPack.available(this);
        showWaiting();
    }

    @Override protected void onStart() { super.onStart(); if (ready) for (GameScreen g : games) g.start(); }
    @Override protected void onStop() { super.onStop(); for (GameScreen g : games) g.stop(); }

    private void showWaiting() {
        current = null;
        frame.removeAllViews();
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER);
        panel.setPadding(32, 24, 32, 24);
        TextView label = new TextView(this);
        label.setGravity(Gravity.CENTER);
        label.setTextColor(0xffeeeeee);
        label.setTextSize(18);
        label.setText(ready ? "Waiting for Korean FireRed dialogue"
                : "Create a data pack with PlayToLearn Setup on your PC.");
        panel.addView(label);
        if (!ready) {
            Button open = new Button(this);
            open.setText("Import data pack");
            open.setOnClickListener(view -> {
                Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
                startActivityForResult(picker, IMPORT_PACK);
            });
            panel.addView(open);
        }
        frame.addView(panel, new FrameLayout.LayoutParams(-1, -1));
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != IMPORT_PACK || result != RESULT_OK || data == null || data.getData() == null) return;
        String failure;
        try {
            DataPack.install(this, data.getData());
            Toast.makeText(this, "Data pack installed", Toast.LENGTH_SHORT).show();
            recreate();
            return;
        } catch (java.io.IOException | RuntimeException e) {
            failure = e.getMessage();
        }
        Toast.makeText(this, "Could not open data pack. " + failure, Toast.LENGTH_LONG).show();
    }

    /** The launcher opened us again for another game: drop the old picture until that game is heard. */
    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); clear.run(); }

    /** A game sent data. */
    void heard(GameScreen g) {
        long now = SystemClock.elapsedRealtime();
        if (g != current && (current == null || now - current.heard > QUIET)) {
            current = g;
            frame.removeAllViews();
            frame.addView(g);
        }
        g.heard = now;
        if (g == current) { frame.removeCallbacks(clear); frame.postDelayed(clear, GONE); }
    }

    void problem(String text) {
        TextView t = new TextView(this);
        t.setText(text); t.setTextColor(0xff9aa39c); t.setTextSize(20); t.setGravity(Gravity.CENTER);
        frame.addView(t);
    }

    /** Buttons go to whichever screen was used last, so hand them to the game on the top screen. */
    private void focusGame() {
        startActivity(new Intent(this, FocusTop.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_ANIMATION),
                ActivityOptions.makeBasic().setLaunchDisplayId(Display.DEFAULT_DISPLAY).toBundle());
    }

    /** While the game has the buttons this window cannot be focused, so touching it does not take them away.
     *  When this is the active screen it must be focusable: Android calls an app that gets a button without focus "not responding". */
    @Override public void onTopResumedActivityChanged(boolean active) {
        if (!ready || getDisplay().getDisplayId() == Display.DEFAULT_DISPLAY) return;
        if (!active) { getWindow().addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE); return; }
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE);
        focusGame();
    }

    @Override public boolean dispatchTouchEvent(MotionEvent e) {
        if (current == null) return super.dispatchTouchEvent(e);
        if (e.getActionMasked() == MotionEvent.ACTION_UP && current != null) current.tap(e.getX(), e.getY());
        return true;
    }

    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        if (!e.isFromSource(InputDevice.SOURCE_GAMEPAD)) return super.dispatchKeyEvent(e);
        if (getDisplay().getDisplayId() != Display.DEFAULT_DISPLAY) focusGame();
        return true; // B would otherwise close the app
    }

}
