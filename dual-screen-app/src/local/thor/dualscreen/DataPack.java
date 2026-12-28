package local.thor.dualscreen;

import android.content.Context;
import android.graphics.BitmapFactory;
import android.net.Uri;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

final class DataPack {
    private static final int LIMIT = 4 * 1024 * 1024;
    private static final String PATH = "firered/";

    static final class Content {
        final PokemonText text;
        final Frames frames;

        Content(InputStream lines, InputStream words, InputStream frames) throws IOException {
            text = new PokemonText(lines, words, true);
            this.frames = new Frames(frames, 10);
        }
    }

    private static File file(Context app) {
        return new File(app.getFilesDir(), "firered.zip");
    }

    static boolean available(Context app) {
        if (file(app).isFile()) return true;
        try (InputStream ignored = app.getAssets().open(PATH + "lines.txt")) {
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    static Content load(Context app) throws IOException {
        if (file(app).isFile()) return read(file(app));
        try (InputStream lines = app.getAssets().open(PATH + "lines.txt");
             InputStream words = app.getAssets().open(PATH + "words.txt");
             InputStream frames = app.getAssets().open(PATH + "frames.png")) {
            return new Content(lines, words, frames);
        }
    }

    static void install(Context app, Uri uri) throws IOException {
        File pending = File.createTempFile("firered-", ".zip", app.getFilesDir());
        try {
            try (InputStream input = app.getContentResolver().openInputStream(uri);
                 FileOutputStream output = new FileOutputStream(pending)) {
                if (input == null) throw new IOException("File is unavailable.");
                copy(input, output);
            }
            read(pending);
            if (!pending.renameTo(file(app))) throw new IOException("Could not save the data pack.");
        } finally {
            pending.delete();
        }
    }

    private static Content read(File source) throws IOException {
        try (ZipFile zip = new ZipFile(source)) {
            if (zip.size() != 3) throw new IOException("Choose PlayToLearn-Data.zip.");
            byte[] frame = entry(zip, "frames.png");
            BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeByteArray(frame, 0, frame.length, bounds);
            if (bounds.outWidth != 49 || bounds.outHeight != 576) {
                throw new IOException("Invalid FireRed frames.");
            }
            return new Content(new ByteArrayInputStream(entry(zip, "lines.txt")),
                    new ByteArrayInputStream(entry(zip, "words.txt")), new ByteArrayInputStream(frame));
        }
    }

    private static byte[] entry(ZipFile zip, String name) throws IOException {
        ZipEntry entry = zip.getEntry(PATH + name);
        if (entry == null || entry.isDirectory() || entry.getSize() <= 0 || entry.getSize() > LIMIT) {
            throw new IOException("Missing or invalid " + name);
        }
        try (InputStream input = zip.getInputStream(entry)) {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            copy(input, output);
            return output.toByteArray();
        }
    }

    private static void copy(InputStream input, java.io.OutputStream output) throws IOException {
        byte[] buffer = new byte[8192];
        int total = 0;
        for (int count; (count = input.read(buffer)) != -1;) {
            total += count;
            if (total > LIMIT) throw new IOException("The data pack is too large.");
            output.write(buffer, 0, count);
        }
    }
}
