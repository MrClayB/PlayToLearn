package local.thor.dualscreen;

import java.io.Closeable;
import java.io.IOException;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;

/** A game that sends one small UDP packet per update. */
abstract class UdpScreen extends GameScreen {
    private volatile DatagramSocket socket;

    UdpScreen(Main app, int port) { super(app, port); }

    /** Checks one packet. Returns what to run on the UI thread, or null if the packet is not valid. */
    abstract Runnable packet(byte[] b, int length);

    @Override Closeable open(InetAddress local) throws IOException { return socket = new DatagramSocket(port, local); }

    @Override void read() throws IOException {
        DatagramSocket s = socket;
        DatagramPacket p = new DatagramPacket(new byte[2048], 2048);
        while (true) {
            p.setLength(2048);
            s.receive(p);
            Runnable update = packet(p.getData(), p.getLength());
            if (update != null) app.runOnUiThread(() -> { app.heard(this); update.run(); });
        }
    }
}
