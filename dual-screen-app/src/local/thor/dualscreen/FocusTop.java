package local.thor.dualscreen;

import android.app.Activity;
import android.os.Bundle;

/** Invisible: opening it on the top screen moves button focus there, then it closes and the game has the buttons. */
public class FocusTop extends Activity {
    @Override protected void onCreate(Bundle b) { super.onCreate(b); finish(); }
}
