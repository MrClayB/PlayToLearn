"""Every English string left in the ROM, in address order, whether or not anything still points at it."""
from krom import *
WORD = re.compile(r"[A-Za-zé’]{2,}")
def english(lo=0x160000, hi=0x490000):
    out = []; i = lo
    while i < hi:
        if K[i] in (0xFF, 0): i += 1; continue
        if K[i - 1] not in (0xFF, 0, 2, 3): i += 1; continue
        t, e = tokens(K, i)
        if t is None: i += 1; continue
        s = show(t); L = len(s.replace(' ', ''))
        good = sum(len(w) for w in WORD.findall(re.sub(r"\{..\}", "", s)))
        if 0x1722CD <= i < 0x1C6A00 and hangul(s) == 0 and re.search('[A-Za-z]|[…!?-]{1,}', s) and not re.search('[À-ÈÊ-Üà-èê-ü¿¡]', s): out.append((i, e, t, s)); i = e
        elif hangul(s) == 0 and L >= 3 and good >= .7 * len(re.sub(r"\{..\}| ", "", s)) and re.search("[aeiouyAEIOUY]", s) and not re.search("[À-ÈÊ-Üà-èê-ü¿¡]", s): out.append((i, e, t, s)); i = e
        else: i += 1
    return out
if __name__ == "__main__":
    import collections
    o = english(); print(len(o)); prev = 0; run = []
    for x in o + [(1 << 30, 0, 0, "")]:
        if x[0] - prev > 0x400 and run:
            if len(run) > 5: print(hex(run[0][0]), hex(run[-1][1]), len(run), '|', run[0][3][:50], '||', run[-1][3][:50])
            run = []
        run.append(x); prev = x[1]
