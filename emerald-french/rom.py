"""Shared Gen III text decoder."""
C = {0: ' ', 0x1B: 'é', 0x2C: 'er', 0x2D: '&', 0x2E: '+', 0x34: 'Lv', 0x35: '=', 0x36: ';', 0x51: '¿', 0x52: '¡', 0x53: 'PK', 0x54: 'MN', 0x55: 'PO', 0x56: 'Ké', 0x57: 'BL', 0x58: 'OC', 0x59: 'K', 0x5A: 'Í',
     0x5B: '%', 0x5C: '(', 0x5D: ')', 0x68: 'â', 0x6F: 'í', 0x79: '↑', 0x7A: '↓', 0x7B: '←', 0x7C: '→', 0x84: 'ᵉ', 0x85: '<', 0x86: '>',
     0xA0: 'ʳᵉ', 0xAB: '!', 0xAC: '?', 0xAD: '.', 0xAE: '-', 0xAF: '·', 0xB0: '…', 0xB1: '“', 0xB2: '”', 0xB3: '‘', 0xB4: '’',
     0xB5: '♂', 0xB6: '♀', 0xB7: '₽', 0xB8: ',', 0xB9: '×', 0xBA: '/', 0xEF: '▶', 0xF0: ':', 0xF1: 'Ä', 0xF2: 'Ö', 0xF3: 'Ü',
     0xF4: 'ä', 0xF5: 'ö', 0xF6: 'ü'}
for i, ch in enumerate('ÀÁÂÇÈÉÊËÌ'): C[1 + i] = ch
for i, ch in enumerate('ÎÏÒÓÔŒÙÚÛÑßàá'): C[0x0B + i] = ch
for i, ch in enumerate('çèéêëì'): C[0x19 + i] = ch
for i, ch in enumerate('îïòóôœùúûñºª'): C[0x20 + i] = ch
for i in range(10): C[0xA1 + i] = str(i)
for i in range(26): C[0xBB + i] = chr(65 + i); C[0xD5 + i] = chr(97 + i)
# extra bytes after FC <code>
FC = {1: 1, 2: 1, 3: 1, 4: 3, 5: 1, 6: 1, 7: 0, 8: 1, 9: 0, 10: 0, 11: 2, 12: 1, 13: 1, 14: 1, 15: 0, 16: 2, 17: 1, 18: 1, 19: 1, 20: 1, 21: 0, 22: 0, 23: 0, 24: 0}

def tokens(b, i):
    """Tokens of the string at i: (kind, value) list and end offset (after FF); None if it is not text."""
    out = []; n = len(b)
    while i < n:
        c = b[i]; i += 1
        if c == 0xFF: return out, i
        if c == 0xFD: out.append(('v', b[i])); i += 1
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

def show(t): return ''.join(v if k in 'tnl' else '\n\n' if k == 'p' else '{%02X}' % v if k == 'v' else '' for k, v in t)
