import numpy as np, pickle, collections
from krom import *
a = np.frombuffer(K, np.uint8).astype(np.uint32)
w = a[:-3] | a[1:-2] << 8 | a[2:-1] << 16 | a[3:] << 24
loc = np.nonzero((w >= 0x08000200) & (w < 0x09000000))[0]
refs = {}
for t, l in zip((w[loc] - 0x08000000).tolist(), loc.tolist()): refs.setdefault(t, []).append(l)
out = {}
for t, ls in refs.items():
    tk, end = tokens(K, t)
    if tk is None or end - t < 3: continue
    s = show(tk)
    if hangul(s) < 1: continue
    out[t] = (end, tk, ls)
pickle.dump(out, open("k.pkl", "wb"))
h = collections.Counter(k >> 16 for k in out); print(len(out), {hex(k): v for k, v in sorted(h.items())})
