"""Pairs each Korean string with the English one it replaced. The translation kept the original order, and the replaced English
is what nothing points at any more. First pass: shape (pages, variables, punctuation, length) and names; later passes also use
the word pairs learned from the pass before."""
import numpy as np, pickle, sys, collections
from krom import *
from english import english
from tables import names
def load():
    a = np.frombuffer(K, np.uint8).astype(np.uint32); w = a[:-3] | a[1:-2] << 8 | a[2:-1] << 16 | a[3:] << 24
    P = set((w[(w >= 0x08000200) & (w < 0x09000000)] - 0x08000000).tolist())
    E = [x for x in english() if x[0] not in P or 0x1722CD <= x[0] < 0x1C6A00]
    o = pickle.load(open("k.pkl", "rb"))
    KO = [(k, *o[k][:2], show(o[k][1]), o[k][2]) for k in sorted(o) if K[k - 1] in (0xFF, 0) and (0x731000 <= k < 0x76B400 or 0xA2E600 <= k < 0xA55D00) and hangul(show(o[k][1]))]
    return KO, E
# the translator stored these blocks in another order: Korean from, to, English from, to
BLOCKS = [(0x731000, 0x732100, 0x3E7F00, 0x3ECC00), (0x732100, 0x736EA7, 0x3D4F00, 0x3DB100), (0x736EA7, 0x76B400, 0x172200, 0x1BBA00),
          (0xA2E600, 0xA30020, 0x1A4F00, 0x1A7400), (0xA30020, 0xA30E00, 0x1B14D0, 0x1BC400), (0xA30E00, 0xA41A00, 0x1BC380, 0x41F300), (0xA41A00, 0xA42DB0, 0x1C5600, 0x1C6A00), (0xA42DB0, 0xA45480, 0x415A00, 0x41F300),
          (0xA45480, 0xA4B880, 0x482800, 0x488780), (0xA4B880, 0xA4C130, 0x24F400, 0x24FC00), (0xA4C130, 0xA4C330, 0x463E00, 0x464100), (0xA4C330, 0xA4E900, 0x454200, 0x45A000), (0xA4E900, 0xA55D00, 0x444C00, 0x44E900)]
def shape(x):
    t, s = x[2], x[3]; v = collections.Counter(b for a, b in t if a == 'v')
    return [sum(a == 'p' for a, _ in t), sum(v.values()), v[1], v[2], v[6], s.count('?'), s.count('!'), len(re.findall(r'\d', s)), min(s.count('…'), 1)]
W = np.array([.7, .6, .5, .4, .8, .6, .3, .4, .2])
NAMES = [(k, e) for k, e in names().items() if len(k) >= 3 and len(e) >= 4]
def grams(s):
    r = set()
    for w in re.findall("[가-힣]+", s): r |= {w[i:i + 2] for i in range(len(w) - 1)} | ({w} if len(w) == 1 else set())
    return r
def words(s): return {w for w in re.findall(r"[a-zé]{3,}|\d+", s.lower())}
def align(KO, E, learned):
    n, m = len(KO), len(E)
    fk = np.array([shape(x) for x in KO], np.float32); fe = np.array([shape(x) for x in E], np.float32)
    lk = np.array([len(re.sub(r"\{..\}|[ |]", "", x[3])) + 2 for x in KO]); le = np.array([len(x[3]) + 5 for x in E])
    S = np.empty((n, m), np.float32); L = np.log(le)
    for i in range(n): S[i] = 1.2 - np.minimum(np.abs(fe - fk[i]) @ W, 3) - 1.5 * np.minimum(np.abs(L - np.log(lk[i] * 2.3)), 1.5)
    ks = [x[3] for x in KO]; es = [x[3] for x in E]
    for k, e in NAMES:
        a = [i for i, s in enumerate(ks) if k in s]; b = [j for j, s in enumerate(es) if e in s]
        if a and b and len(a) < 60: S[np.ix_(a, b)] += 1.5
    if learned is not None:
        GK, GE, M = learned; at = [ROW[x[0]] for x in E]; be = BE[at]; ne = np.maximum(NE[at], 2)
        for i in range(n):
            g = [GK[x] for x in grams(ks[i]) if x in GK]
            if g: S[i] += 3 * np.minimum((M[g].max(0) @ be.T) / ne, 1)
    gap = -.9
    prev = np.zeros(m + 1, np.float32); tr = np.zeros((n + 1, m + 1), np.int8); J = np.arange(m + 1)
    for i in range(1, n + 1):
        diag = prev[:-1] + S[i - 1]; up = prev + gap
        best = up.copy(); best[1:] = np.maximum(up[1:], diag); tr[i, 1:] = diag > up[1:]
        g = gap if i < n else 0
        run = np.maximum.accumulate(best - g * J) + g * J
        tr[i][run > best + 1e-4] = 2; prev = run
    i, j = n, m; R = []
    while i > 0 and j > 0:
        if tr[i, j] == 1: R.append((i - 1, j - 1, float(S[i - 1, j - 1]))); i -= 1; j -= 1
        elif tr[i, j] == 2: j -= 1
        else: i -= 1
    return R[::-1]
def learn(pairs, E):
    global BE, NE, ROW
    ROW = {x[0]: j for j, x in enumerate(E)}
    ck, ce, c = collections.Counter(), collections.Counter(), collections.Counter()
    for k, e in pairs:
        g, w = grams(k), words(e); ck.update(g); ce.update(w); c.update((a, b) for a in g for b in w)
    GK = {g: i for i, g in enumerate(x for x in ck if ck[x] >= 2)}; GE = {g: i for i, g in enumerate(x for x in ce if ce[x] >= 2)}
    M = np.zeros((len(GK), len(GE)), np.float32)
    for (a, b), v in c.items():
        if v >= 2 and a in GK and b in GE: M[GK[a], GE[b]] = max(0, 2 * v / (ck[a] + ce[b]) - .05) * (1 if v > 2 else .5)
    M = np.sqrt(M)
    BE = np.zeros((len(E), len(GE)), np.float32)
    for j, x in enumerate(E):
        for w in words(x[3]):
            if w in GE: BE[j, GE[w]] = 1
    NE = BE.sum(1); return GK, GE, M
def merge(KO, E, learned):
    """All blocks, then what is left over: runs of unpaired Korean against unpaired English."""
    out = []
    for a, b, c, d in BLOCKS:
        k, e = [x for x in KO if a <= x[0] < b], [x for x in E if c <= x[0] < d]
        out += [(k[i], e[j], s) for i, j, s in align(k, e, learned)]
    done = {}
    for k, e, s in sorted(out, key=lambda x: -x[2]):
        if s > -1.9 and e[0] not in done: done[e[0]] = (k, e, s)
    got = {k[0] for k, _, _ in done.values()}; run, runs = [], []
    for x in KO + [None]:
        if x and x[0] not in got: run.append(x)
        else:
            if len(run) >= 4: runs.append(run)
            run = []
    left = [x for x in E if x[0] not in done and x[0] < 0x4A0000 and len(x[3]) > 5]
    for r in runs if learned is not None else []:
        for i, j, s in align(r, left, learned):
            if s > 1 and left[j][0] not in done: done[left[j][0]] = (r[i], left[j], s)
    return sorted(done.values(), key=lambda x: x[0][0])
if __name__ == "__main__":
    KO, E = load(); print(len(KO), len(E)); learned = None
    for r in range(4):
        out = merge(KO, E, learned); print("pass", r, "pairs", len(out), "score", round(sum(s for *_, s in out)))
        learned = learn([(k[3], e[3]) for k, e, s in out if s > 0], E)
    # gaps in the order: as many Korean lines as English ones between two sure pairs
    p = {k[0]: e[0] for k, e, _ in out}; used = set(p.values()); n = 0
    while n < len(KO):
        if KO[n][0] in p: n += 1; continue
        m = n
        while m < len(KO) and KO[m][0] not in p: m += 1
        if n and m < len(KO):
            free = [e for e in E if p[KO[n - 1][0]] < e[0] < p[KO[m][0]] and e[0] not in used]
            if len(free) == m - n < 12: out += [(k, e, -9.) for k, e in zip(KO[n:m], free)]
        n = m
    out.sort(key=lambda x: x[0][0]); print("with filled gaps", len(out))
    pickle.dump((KO, E, out), open("kpairs.pkl", "wb"))
