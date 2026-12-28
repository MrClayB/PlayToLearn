package local.thor.dualscreen;

import android.view.View;
import java.io.Closeable;
import java.io.IOException;
import java.net.InetAddress;

/** One game: its feed and its picture. Most games only need UdpScreen. */
abstract class GameScreen extends View {
    final Main app;
    final int port;
    long heard; // last data, kept by Main
    private Closeable feed;

    GameScreen(Main app, int port) { super(app); this.app = app; this.port = port; }

    /** Opens the port on this device only. */
    abstract Closeable open(InetAddress local) throws IOException;
    /** Reads until the port is closed. Runs on its own thread; post(...) results, and call app.heard(this) there. */
    abstract void read() throws IOException;

    /** A touch on this game's picture. */
    void tap(float x, float y) { }

    void start() {
        try { feed = open(InetAddress.getByName("127.0.0.1")); } catch (IOException e) { app.problem("Port " + port + " is in use"); return; }
        new Thread(() -> { try { read(); } catch (IOException e) { /* closed by stop() */ } }).start();
    }

    void stop() {
        try { if (feed != null) feed.close(); } catch (IOException e) { /* already closed */ }
        feed = null;
    }
}
