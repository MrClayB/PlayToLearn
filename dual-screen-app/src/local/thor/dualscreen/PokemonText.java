package local.thor.dualscreen;

import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** French to Spanish or Korean to English for one Pokemon game. In ../emerald-french and ../firered-korean, build_data.py makes its lines.txt, and fr_words.py or ko_words.py its words.txt. */
final class PokemonText {
    /** One message. When both languages have the same number of pages they are shown page by page. */
    static final class Message {
        final String[] original, english; // english is null when the line is unknown
        Message(String original, String english) {
            this.original = original.split("\f");
            this.english = english == null ? null : english.split("\f");
        }
        /** The English for one French page, or the whole message if the pages do not line up. */
        String english(int page) {
            if (english == null) return null;
            return english.length == original.length ? english[page] : String.join("\n\n", english);
        }
    }

    /** A line with gaps for names. In the text, a gap is a char from U+E000: the number of the game's variable.
     *  U+E1xx after a gap is a Korean particle: its form depends on the name. */
    private static final class Template {
        final String original, english, longest;
        final int letters;
        Pattern pattern;
        Template(String original, String english) {
            this.original = original; this.english = english;
            String best = "";
            int n = 0;
            for (String part : original.split("[\uE000-\uE1FF]")) {
                if (part.length() > best.length()) best = part;
                for (int i = 0; i < part.length(); i++) if (Character.isLetter(part.charAt(i))) n++;
            }
            longest = best; letters = n;
        }
        Matcher match(String text) {
            if (!text.contains(longest)) return null;
            if (pattern == null) {
                StringBuilder p = new StringBuilder(), literal = new StringBuilder();
                for (int i = 0; i < original.length(); i++) {
                    char c = original.charAt(i);
                    if (!gap(c) && forms(c) == null) { literal.append(c); continue; }
                    if (literal.length() > 0) { p.append(Pattern.quote(literal.toString())); literal.setLength(0); }
                    p.append(gap(c) ? "([^\f]*?)" : "(?:" + forms(c)[0] + "|" + forms(c)[1] + ")");
                }
                if (literal.length() > 0) p.append(Pattern.quote(literal.toString()));
                pattern = Pattern.compile(p.toString());
            }
            Matcher m = pattern.matcher(text);
            return m.matches() ? m : null;
        }
    }

    private static final int FEWEST = 3, FEWEST_KOREAN = 2; // letters a line with gaps must have, or it would fit anything
    private static final Pattern MOVE = Pattern.compile("([^\f]+)의 ([^\f]+?)(?:[을를] 사용했다|[을를] 했다| ?했다| 공격|)!"); // the endings the ROM has at 0xA3A718, one per kind of move
    private final boolean korean;
    private final String[] chars;
    private final Map<String, String> exact = new HashMap<>();
    private final List<Template> templates = new ArrayList<>(); // most letters first
    private final Map<String, String> words = new HashMap<>();

    PokemonText(InputStream in, InputStream wordList, boolean korean) throws IOException {
        this.korean = korean;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(wordList, StandardCharsets.UTF_8))) {
            for (String l; (l = r.readLine()) != null; ) {
                int tab = l.indexOf('\t');
                if (tab < 1) throw new IOException("Invalid word data");
                words.put(l.substring(0, tab), l.substring(tab + 1));
            }
        }
        try (BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
            String header = r.readLine();
            if (header == null) throw new IOException("Missing character table");
            chars = header.split("\t", -1);
            if (chars.length != 256) throw new IOException("Invalid character table");
            for (String l; (l = r.readLine()) != null; ) {
                int tab = l.indexOf('\t');
                if (tab < 1) throw new IOException("Invalid dialogue data");
                String english = l.substring(tab + 1).replace('\1', '\n').replace('\2', '\f');
                String original = particles(flat(l.substring(0, tab).replace('\1', '\n').replace('\2', '\f')));
                boolean gaps = false;
                for (int i = 0; i < original.length() && !gaps; i++) gaps = gap(original.charAt(i));
                if (!gaps) exact.putIfAbsent(original, english);
                else { Template t = new Template(original, english); if (t.letters >= (korean ? FEWEST_KOREAN : FEWEST)) templates.add(t); }
            }
        }
        templates.sort((a, b) -> b.letters - a.letters);
    }

    private static boolean gap(char c) { return c >= '\uE000' && c <= '\uE0FF'; }

    /** Korean particles the game writes as one code: the form after a consonant, and after a vowel. */
    private static String[] forms(char c) {
        switch (c) {
            case '\uE1ED': return new String[] {"아", "야"};
            case '\uE1EE': return new String[] {"과", "와"};
            case '\uE1EF': return new String[] {"은", "는"};
            case '\uE1F0': return new String[] {"을", "를"};
            case '\uE1F1': return new String[] {"이", "가"};
            case '\uE1F2': return new String[] {"이", ""};
            case '\uE1F4': return new String[] {"으로", "로"};
            default: return null;
        }
    }

    /** Writes out the particles, except after a gap. */
    private static String particles(String s) {
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            String[] f = forms(s.charAt(i));
            int before = out.length() - 1;
            while (f != null && before >= 0 && !Character.isLetterOrDigit(out.charAt(before)) && !gap(out.charAt(before))) before--;
            if (f == null || before < 0 || gap(out.charAt(before))) { out.append(s.charAt(i)); continue; }
            char c = Character.toUpperCase(out.charAt(before));
            boolean hangul = c >= '가' && c <= '힣';
            boolean consonant = hangul ? (c - '가') % 28 != 0 : "013678LMNR".indexOf(c) >= 0;
            boolean l = hangul ? (c - '가') % 28 == 8 : "178LR".indexOf(c) >= 0; // "ro" also follows an l
            out.append(f[consonant && !(l && f[1].equals("로")) ? 0 : 1]);
        }
        return out.toString();
    }

    /** Two bytes to one of the 2350 usual syllables, or to punctuation and particles. Null if there is none. */
    private static String syllable(int high, int low) {
        if (high == 0x41) {
            int i = "\u00E0\u00E1\u00E4\u00E5\u00E7\u00E8\u00E9\u00EA".indexOf(low);
            if (i >= 0) return ".-…·“”:’".substring(i, i + 1);
            return forms((char) (0xE100 + low)) == null ? null : String.valueOf((char) (0xE100 + low));
        }
        int n = (high - 0x37) * 239 + low - 1;
        if (low == 0 || low > 239 || n >= 2350) return null;
        return new String(new byte[] {(byte) (0xB0 + n / 94), (byte) (0xA1 + n % 94)}, Charset.forName("EUC-KR"));
    }

    /** Line breaks do not matter for matching; pages do. */
    private static String flat(String s) { return s.replace('\n', ' ').replaceAll(" +", " ").replaceAll(" ?\f ?", "\f").trim(); }

    /** Game bytes to text, up to 0xFF or the end. Null if they are not text. */
    String decode(byte[] b, int from, int end) {
        StringBuilder s = new StringBuilder();
        for (int i = from; i < end; i++) {
            int c = b[i] & 255;
            if (c == 0xFF) break;
            if (c == 0xFE || c == 0xFA) s.append('\n');
            else if (c == 0xFB) s.append('\f');
            else if (c == 0xFC) i += 1 + (i + 1 < end ? extra(b[i + 1]) : 0);
            else if (c >= 0xF7 && c <= 0xF9) i++;
            else if (korean && c >= 0x37 && c <= 0x41) {
                String k = i + 1 < end ? syllable(c, b[++i] & 255) : null;
                if (k == null) return null;
                s.append(k);
            }
            else if (chars[c].isEmpty()) return null;
            else s.append(chars[c]);
        }
        return particles(s.toString());
    }

    /** Bytes that follow a 0xFC control code. */
    private static int extra(int code) {
        switch (code) {
            case 7: case 9: case 10: case 15: case 21: case 22: case 23: case 24: return 0;
            case 4: return 3;
            case 11: case 16: return 2;
            default: return 1;
        }
    }

    /** The page being typed: pages before this position. */
    static int page(byte[] b, int from, int position) {
        int page = 0;
        for (int i = from; i < from + position; i++) {
            if (b[i] == (byte) 0xFB) page++;
            else if (b[i] == (byte) 0xFC) i += 1 + extra(b[i + 1]);
        }
        return page;
    }

    /** The English for a message, or null. */
    String find(String original) {
        String text = flat(original), english = exact.get(text);
        if (english != null) return english;
        for (Template t : templates) {
            Matcher m = t.match(text);
            if (m != null) return fill(t, m);
        }
        Matcher move = MOVE.matcher(text);
        if (korean && move.matches() && exact.containsKey(move.group(2))) return name(move.group(1)) + " used\n" + exact.get(move.group(2)) + "!";
        // the game sometimes joins messages: try the pages one by one
        String[] pages = text.split("\f");
        if (pages.length < 2) return null;
        StringBuilder all = new StringBuilder();
        for (String p : pages) {
            String e = find(p);
            if (e == null || e.contains("\f")) return null;
            all.append(all.length() == 0 ? "" : "\f").append(e);
        }
        return all.toString();
    }

    private String fill(Template t, Matcher m) {
        Map<Character, String> values = new HashMap<>();
        for (int i = 0, group = 0; i < t.original.length(); i++)
            if (gap(t.original.charAt(i))) values.putIfAbsent(t.original.charAt(i), name(m.group(++group)));
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < t.english.length(); i++) {
            char c = t.english.charAt(i);
            if (!gap(c)) s.append(c);
            else s.append(values.getOrDefault(c, ""));
        }
        return s.toString();
    }

    /** A Pokemon, item, move or person in a gap. Names the player chose stay as they are. */
    private String name(String original) {
        String e = exact.get(original.trim());
        if (e != null) return e;
        if (original.endsWith(" ennemi")) return name(original.substring(0, original.length() - 7)) + " enemigo";
        if (original.endsWith(" sauvage")) return name(original.substring(0, original.length() - 8)) + " salvaje";
        if (original.startsWith("상대 ")) return "Foe " + name(original.substring(3));
        if (original.startsWith("야생 ")) return "Wild " + name(original.substring(3));
        if (original.startsWith("동료 ")) return "Ally " + name(original.substring(3));
        return original;
    }

    /** Where the word around a place in a text begins and ends, or null when there is no word. */
    int[] place(String text, int at) {
        if (at == text.length() || !Character.isLetter(text.charAt(at))) at--; // a tap on the right half of a last letter
        if (at < 0 || !Character.isLetter(text.charAt(at))) return null;
        int[] whole = around(text, at, "-’'"); // rendez-vous, d’accord
        return words.containsKey(cut(text, whole)) ? whole : around(text, at, "");
    }

    /** The translation of the word at a place that place() gave, "?" when the list does not have it. */
    String word(String text, int[] place) {
        String s = cut(text, place), e = words.get(s);
        // a name with a particle
        if (korean) for (int n = s.length() - 1; e == null && n > 1; n--) e = words.get(s.substring(0, n));
        return e == null ? "?" : e;
    }

    private static String cut(String text, int[] place) { return text.substring(place[0], place[1]).toLowerCase(Locale.ROOT); }

    private static int[] around(String text, int at, String joins) {
        int a = at, b = at + 1;
        while (a > 0 && (Character.isLetter(text.charAt(a - 1)) || joins.indexOf(text.charAt(a - 1)) >= 0)) a--;
        while (b < text.length() && (Character.isLetter(text.charAt(b)) || joins.indexOf(text.charAt(b)) >= 0)) b++;
        return new int[] {a, b};
    }

    private String word(String text, int at) { return word(text, place(text, at)); }

    /** Self-check, run by build.sh: every line in the file, with its gaps filled in, must be found again. */
    public static void main(String[] args) throws IOException {
        PokemonText t = check("assets/firered/lines.txt", true, "피카");
        assert "Go! PIKACHU!".equals(t.find("가랏! 피카츄!")) : t.find("가랏! 피카츄!");
        assert "Foe CHARMANDER used\nSCRATCH!".equals(t.find("상대 파이리의\n할퀴기 공격!")) && "BULBASAUR used\nTACKLE!".equals(t.find("이상해씨의\n몸통박치기!"));
        assert "house".equals(t.word("집에서 나와", 2)) && "Pikachu".equals(t.word("피카츄한테서", 0)) : t.word("피카츄한테서", 0);
        byte[] k = {0x40, 0x04, 0x3F, 0x0F, 0x3A, 0x76, 0x41, (byte) 0xEF, 0, 0x40, 0x04, 0x41, (byte) 0xF4, (byte) 0xFF}; // after a consonant, after a vowel
        assert "포켓몬은 포로".equals(t.decode(k, 0, k.length)) : t.decode(k, 0, k.length);
    }

    private static PokemonText check(String file, boolean korean, String name) throws IOException {
        PokemonText t = new PokemonText(new FileInputStream(file), new FileInputStream(file.replace("lines", "words")), korean);
        int wrong = 0;
        long slowest = 0;
        for (Template x : t.templates) {
            String text = particles(x.original.replaceAll("[\uE000-\uE0FF]", name)), want = x.english.replaceAll("[\uE000-\uE0FF]", name);
            long start = System.nanoTime();
            String got = t.find(text);
            slowest = Math.max(slowest, System.nanoTime() - start);
            // two lines can be the same in the original and differ in English; one that reads the same length is fine
            if (got == null) throw new AssertionError("Not found: " + x.original);
            if (!got.replace(name, "").equals(want.replace(name, "")) && ++wrong <= Integer.getInteger("show", 0))
                System.out.println(text.replace('\f', '|') + "\n   want " + want.replace('\n', ' ') + "\n   got  " + got.replace('\n', ' '));
        }
        System.out.println(file + ": " + t.exact.size() + " lines, " + t.templates.size() + " with names, " + wrong + " ambiguous, slowest " + slowest / 1000000 + " ms");
        assert wrong < t.templates.size() / 20;
        return t;
    }
}
