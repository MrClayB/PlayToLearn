"""Loads the Korean FireRed (a fan translation of the US 1.1 game, with the English text still inside) and decodes its text."""
import os, re, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../emerald-french"))
from pathlib import Path
from rom import C, FC, tokens as english_tokens
C = {**C, **dict(zip(range(0x42, 0x4E), '아트레이너소조사션리보스')), 0x60: '마'}  # one-byte syllables, for long trainer classes
K = Path(os.environ["PLAYTOLEARN_KOREAN_ROM"]).read_bytes()
USA = Path(os.environ["PLAYTOLEARN_USA_ROM"]).read_bytes()
KS = [bytes([a, b]).decode("euc-kr") for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF)]
# 0x41xx: punctuation, and particles the game picks to suit the word before them. Lower codes are leftover Japanese.
EXTRA = {0xE0: '.', 0xE1: '-', 0xE4: '…', 0xE5: '·', 0xE7: '“', 0xE8: '”', 0xE9: ':', 0xEA: '’', 0xED: '\uE1ED', 0xEE: '\uE1EE', 0xEF: '\uE1EF', 0xF0: '\uE1F0', 0xF1: '\uE1F1', 0xF2: '\uE1F2', 0xF4: '\uE1F4'}
def syllable(lead, low):
    if lead == 0x41: return EXTRA.get(low)
    n = (lead - 0x37) * 239 + low - 1
    return KS[n] if 1 <= low <= 0xEF and n < 2350 else None
def tokens(b, i):
    """Like rom.tokens, plus two-byte Korean syllables (lead 0x37-0x41)."""
    out = []; n = len(b) - 1
    while i < n:
        c = b[i]; i += 1
        if c == 0xFF: return out, i
        if 0x37 <= c <= 0x41:
            s = syllable(c, b[i]); i += 1
            if not s: return None, i
            out.append(('t', s))
        elif c == 0xFD: out.append(('v', b[i])); i += 1
        elif c == 0xFC:
            k = b[i]
            if k not in FC: return None, i
            out.append(('c', bytes(b[i:i + 1 + FC[k]]))); i += 1 + FC[k]
        elif c in (0xF7, 0xF8, 0xF9): out.append(('s', bytes([c, b[i]]))); i += 1
        elif c == 0xFE: out.append(('n', '\n'))
        elif c == 0xFB: out.append(('p', '\f'))
        elif c == 0xFA: out.append(('l', '\n'))
        elif c in C: out.append(('t', C[c]))
        else: return None, i
        if len(out) > 1500: return None, i
    return None, i
def show(t): return ''.join(v if k in 'tnl' else ' | ' if k == 'p' else '{%02X}' % v if k == 'v' else '' for k, v in t).replace('\n', ' ')
def hangul(s): return sum('가' <= c <= '힣' for c in s)
