"""Writes ../dual-screen-app/assets/firered/lines.txt (Korean <tab> English). Same format as Emerald's; its first line is the game's one-byte character table. Run kstrings.py and kalign.py first."""
import pickle
from krom import *
from tables import names, one
KO, E, out = pickle.load(open("kpairs.pkl", "rb"))
ko = {x[0]: x for x in KO}
# credits and Mystery Gift are in another order in the two games and are not dialogue
got = {k[0]: e[2] for k, e, _ in out if not 0xA42FD4 <= k[0] < 0xA4468C and not 0x41D200 <= e[0] < 0x41DF00 and not re.search("[º¿¡ÀÁÂÇÈÊËÌ]", e[3])}
A = {0x7447EC: 0x1817C6, 0x744894: 0x1818D0, 0x755C90: 0x1960B0, 0x759E28: 0x19A9BB, 0x759E80: 0x19AA5F, 0x760A18: 0x1A3342, 0x760A88: 0x1A33F1, 0x760ACC: 0x1A3453,
     0xA30B48: 0x1B22F4, 0xA30B6C: 0x1B2328, 0xA30BA4: 0x1B2380, 0xA30BE4: 0x1B23EA, 0xA30C28: 0x1B2458, 0xA30C78: 0x1B24C0, 0xA3734C: 0x1C5CE8, 0xA3746C: 0x1C5E2D, 0xA37490: 0x1C5E5A, 0xA37534: 0x1C5F25, 0xA37544: 0x1C5F35, 0xA3756C: 0x1C5F64,
     0xA32EE8: 0x1BFAAE, 0xA32FB4: 0x1BFB7C, 0xA32FEC: 0x1BFBCD, 0xA34300: 0x1C128A, 0xA3432C: 0x1C12BE, 0xA34348: 0x1C12E6,
     0xA30E38: 0x1B276E, 0xA30E94: 0x1B281E, 0xA30EBC: 0x1B2853, 0xA30EE0: 0x1B2887,
     0xA41B5C: 0x41BD80, 0xA41C44: 0x41BEE6, 0xA41D94: 0x41C11F, 0xA41EA8: 0x41C2AB, 0xA41F74: 0x41C3F4,
     0xA42CD8: 0x1BF08A, 0xA42CF8: 0x1BF0C6, 0xA42DD4: 0x1BF1D9, 0xA42DE8: 0x1BF1EE, 0xA42E00: 0x1BF225, 0xA42E24: 0x1BF25B, 0xA42E38: 0x1BF26E, 0xA42E54: 0x1BF295, 0xA42E7C: 0x1BF2C5,
     0xA42EAC: 0x1BF301, 0xA42F0C: 0x1BF380, 0xA42F60: 0x1BF3DD, 0xA36294: 0x1C3828, 0xA30710: 0x1B1D64, 0x759DC8: 0x19A950}  # out of order, or too different for kalign.py
T = {0x740000: "Can it talk?", 0x748DDC: "ROUTE 15\nWest to FUCHSIA CITY",
     0x74BD53: "Go!", 0x74D043: "I don’t want people to see it.", 0x75789C: "Please come again!", 0x760B00: "Papa keeps lying to me, and won’t\nlet me go out and play!", 0xA301F0: "It is said to be asleep!",
     0xA32FF8: "The two seem to get along very well.", 0xA33018: "The two seem to get along.", 0xA33038: "The two don’t seem to like each other\nmuch.",
     0xA33058: "The two prefer to play with other\nPOKéMON than with each other.", 0xA36FB0: "NEW NAME", 0xA37FA8: "Hit {00} time(s)!", 0xA38333: " won’t go any lower!",
     0xA39B48: "{0F}’s {00} {01}", 0xA39B58: "{10}’s {00} {01}", 0xA39B80: "{0F}’s {00} {01}", 0xA39B90: "{10}’s {00} {01}",
     0xA39C08: "1, 2, and……… Poof!\f", 0xA39C30: "And…\f", 0xA3A59C: "Go! {05}!", 0xA3A5B8: "Go! {00}!", 0xA3A5D4: "Do it! {00}!", 0xA3A748: "HP",
     0xA42C5C: "Hi, glad to meet you!\f…Hey! When someone says hi,\nyou should say hi back!\fSo, come on, introduce yourself.\nTell me your profile!"}
def raw(t): return ''.join(chr(0xE000 + v) if k == 'v' else v if k in 'tnlp' else '' for k, v in t).strip()
lines = {}; clash = 0
def add(k, e):
    global clash
    if not hangul(k) or not re.search("[A-Za-z]", e): return
    if k in lines: clash += lines[k] != e; return
    lines[k] = e
for k, v in T.items(): add(raw(ko[k][2]), re.sub(r'\{(..)\}', lambda m: chr(0xE000 + int(m[1], 16)), v))
for k, a in A.items():
    t = tokens(K, a)[0]; assert t and not hangul(show(t)), hex(a)
    got[k] = t
for k in sorted(got): add(raw(ko[k][2]), raw(got[k]))
for v in "\uE00F\uE010":  # with a gap for the last part these would be too short to recognise
    for k, e in (("올라갔다!", "rose!"), ("팍 올라갔다!", "sharply rose!"), ("떨어졌다!", "fell!"), ("푹 떨어졌다!", "harshly fell!")): add(f"{v}의 \uE000\uE1F1 {k}", f"{v}’s \uE000 {e}")
story_keys = set(lines)
story = len(lines)
# one name can be several things (a move and an item): the first one wins. A name also replaces a short line with the same text, or battles would show it
for k, e in names().items():
    if lines.get(k, e) != e:
        print("name", k, e, "instead of", repr(lines.pop(k)))
        story_keys.discard(k)
    add(k, e)
CLASS = """PKMN TRAINER,PKMN TRAINER,AQUA LEADER,TEAM AQUA,AROMA LADY,RUIN MANIAC,INTERVIEWER,TUBER,TUBER,COOLTRAINER,HEX MANIAC,LADY,BEAUTY,RICH BOY,POKéMANIAC,SWIMMER,BLACK BELT,GUITARIST,KINDLER,CAMPER,BUG MANIAC,PSYCHIC,GENTLEMAN,ELITE FOUR,LEADER,SCHOOL KID,SR. AND JR.,POKéFAN,EXPERT,YOUNGSTER,CHAMPION,FISHERMAN,TRIATHLETE,DRAGON TAMER,BIRD KEEPER,NINJA BOY,BATTLE GIRL,PARASOL LADY,SWIMMER,PICNICKER,TWINS,SAILOR,BOARDER,COLLECTOR,PKMN TRAINER,PKMN BREEDER,PKMN RANGER,MAGMA LEADER,TEAM MAGMA,LASS,BUG CATCHER,HIKER,YOUNG COUPLE,OLD COUPLE,SIS AND BRO,AQUA ADMIN,MAGMA ADMIN,YOUNGSTER,BUG CATCHER,LASS,SAILOR,CAMPER,PICNICKER,POKéMANIAC,SUPER NERD,HIKER,BIKER,BURGLAR,ENGINEER,FISHERMAN,SWIMMER,CUE BALL,GAMER,BEAUTY,SWIMMER,PSYCHIC,ROCKER,JUGGLER,TAMER,BIRD KEEPER,BLACK BELT,RIVAL,SCIENTIST,BOSS,LEADER,TEAM ROCKET,COOLTRAINER,ELITE FOUR,GENTLEMAN,RIVAL,CHAMPION,CHANNELER,TWINS,COOL COUPLE,YOUNG COUPLE,CRUSH KIN,SIS AND BRO,PKMN PROF.,PLAYER,CRUSH GIRL,TUBER,PKMN BREEDER,PKMN RANGER,AROMA LADY,RUIN MANIAC,LADY,PAINTER""".split(",")
assert len(CLASS) == 107
for i, e in enumerate(CLASS): add(one(K, 0x23E5C8 + 13 * i, tokens), e)
# trainers: the English names are gone from this ROM, and the Korean ones are the Japanese names, so spell those out. Known characters by name.
KNOWN = dict(zip("웅 이슬 마티스 민화 독수 초련 강연 비주기 칸나 시바 국화 목호 레드 리프 휘웅 봄이 오용호 풍&란".split(), "BROCK,MISTY,LT. SURGE,ERIKA,KOGA,SABRINA,BLAINE,GIOVANNI,LORELEI,BRUNO,AGATHA,LANCE,RED,LEAF,BRENDAN,MAY,OAK,TATE & LIZA".split(",")))
FIRST = "k kk n d tt r m b pp s ss  j jj ch k t p h".split(" "); MID = "a ae ya yae eo e yeo ye o wa wae oe yo u wo we wi yu eu ui i".split(); LAST = " k k k n n n t l k m l l l p l m p p t t ng t t k t p t".split(" ")
WHOLE = {"츠": "tsu", "즈": "zu", "스": "su", "시": "shi", "후": "fu", "쇼": "sho", "슈": "shu", "쥰": "jun", "죠": "jo"}
def roman(s):
    r = ''
    for c in s:
        n = ord(c) - 0xAC00
        r += WHOLE.get(c) or (FIRST[n // 588] + MID[n % 588 // 28] + LAST[n % 28] if 0 <= n < 11172 else ' & ' if c == '&' else c)
    return r.upper()
for i in range(743):
    n = one(K, 0x23EA20 + 40 * i + 4, tokens)
    if n not in ("더미", "미정"): add(n, KNOWN.get(n) or roman(n))
for k, e in (("오용호박사", "PROF. OAK"), ("남나리", "LANETTE"), ("이수재", "BILL"), ("등나무노인", "MR. FUJI")): add(k, e)
print("lines", story, "names", len(lines) - story, "same Korean, different English", clash)
esc = lambda s: s.replace('\n', '\x01').replace('\f', '\x02')
folder = "../dual-screen-app/assets/firered"; os.makedirs(folder, exist_ok=True)
open(folder + "/lines.txt", "w", encoding="utf-8", newline="\n").write('\t'.join(C.get(i, '') for i in range(256)) + "\n" + ''.join(esc(k) + "\t" + esc(e) + "\n" for k, e in lines.items()))
print(os.path.getsize(folder + "/lines.txt"))
with open(folder + "/names.txt", "w", encoding="utf-8", newline="\n") as output:
    output.writelines(esc(k) + "\t" + esc(e) + "\n" for k, e in lines.items()
                      if k not in story_keys)
