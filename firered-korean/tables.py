"""Pair fixed-width FireRed name tables from the two ROMs."""
from krom import *

def one(b, o, f): t, _ = f(b, o); return show(t).strip() if t else ''
def enc(s): return bytes({v: k for k, v in C.items()}[c] for c in s)

def table_start(name, next_name, stride):
    first = enc(name) + b"\xff"
    second = enc(next_name) + b"\xff"
    start = USA.find(first)
    while start != -1:
        if USA.startswith(second, start + stride):
            return start
        start = USA.find(first, start + 1)
    raise ValueError(f"Could not find the {name} table in the USA FireRed ROM.")

def names():
    result = {}
    for korean, first, second, stride, count in (
        (0x245F5B, "BULBASAUR", "IVYSAUR", 11, 411),
        (0x247111, "POUND", "KARATE CHOP", 13, 354),
        (0x3DB0C4, "MASTER BALL", "ULTRA BALL", 44, 376),
        (0x24FCBD, "STENCH", "DRIZZLE", 13, 77),
    ):
        english = table_start(first, second, stride)
        for i in range(count):
            a = one(K, korean + i * stride, tokens)
            b = one(USA, english + i * stride, english_tokens)
            if hangul(a) and b:
                result.setdefault(a, b)
    return result
