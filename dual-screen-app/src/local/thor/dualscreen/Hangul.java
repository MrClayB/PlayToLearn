package local.thor.dualscreen;

/** Syllables and their sounds, as in pages 1 and 2 of the user's Hangul-Table.pdf. */
final class Hangul {
    static final String CONSONANTS = "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ", VOWELS = "ㅏㅑㅓㅕㅗㅛㅜㅠㅡㅣㅐㅒㅔㅖㅘㅙㅚㅝㅞㅟㅢ";
    static final String[] LABELS = {"k/g", "n", "t/d", "r", "m", "p/b", "s", "ng/null", "ch/j", "ch", "k", "t", "p", "h"};
    private static final String[] FIRST = {"k", "n", "t", "r", "m", "p", "s", "", "ch", "ch", "k", "t", "p", "h"};
    private static final String[] SECOND = {"a", "ya", "eo", "yeo", "o", "yo", "u", "yu", "eu", "i", "ae", "yae", "e", "ye", "wa", "wae", "oe", "wo", "we", "wi", "ui"};
    private static final String UNICODE = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"; // Unicode's order of first consonants

    static String syllable(int consonant, int vowel) {
        return String.valueOf((char) ('가' + (UNICODE.indexOf(CONSONANTS.charAt(consonant)) * 21 + VOWELS.charAt(vowel) - 'ㅏ') * 28));
    }

    static String sound(int consonant, int vowel) { return FIRST[consonant] + SECOND[vowel]; }

    /** Self-check, run by build.sh. With an argument, prints the whole table. */
    public static void main(String[] args) {
        assert (syllable(0, 0) + syllable(7, 9) + syllable(13, 20) + syllable(8, 14)).equals("가이희좌") && sound(8, 14).equals("chwa");
        if (args.length > 0) for (int i = 0; i < 14; i++) {
            StringBuilder s = new StringBuilder(LABELS[i]);
            for (int j = 0; j < 21; j++) s.append(' ').append(syllable(i, j)).append(' ').append(sound(i, j));
            System.out.println(s);
        }
        System.out.println("Hangul OK");
    }
}
