"""Build FireRed window frames from the locally supplied Korean ROM."""
import os, struct
from pathlib import Path
from collections import Counter
from PIL import Image
def colours(rom, o): return [tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) + (255 * (i > 0),) for i, v in enumerate(struct.unpack_from("<16H", rom, o))]
def tile(rom, o, pal):
    im = Image.new("RGBA", (8, 8)); im.putdata([pal[c] for b in rom[o:o + 32] for c in (b & 15, b >> 4)]); return im
INSIDE = (255, 0, 255, 255)
def hollow(im):
    """Marks the white inside of the frame, which the app fills in."""
    white = im.getpixel((24, 24)) if im.getpixel((24, 24))[3] else (255, 255, 255, 255); todo = [(24, 24)]
    while todo:
        x, y = todo.pop()
        if 0 <= x < 48 and 0 <= y < 48 and im.getpixel((x, y)) != INSIDE and (im.getpixel((x, y)) == white or im.getpixel((x, y))[3] == 0):
            im.putpixel((x, y), INSIDE); todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
def main_colour(im):
    """The most common colour that is neither nearly white nor nearly black, strong colours counting double."""
    n = Counter(p[:3] for p in im.get_flattened_data() if p[3] and p != INSIDE)
    def weight(c): return n[c] * (2 if max(c) - min(c) > 60 else 1) * (70 < max(c) and min(c) < 200)
    best = max(n, key=weight)
    return (best if weight(best) else (64, 64, 72)) + (255,)
def frames(rom, table, count):
    """The frames of the options menu: 9 tiles each."""
    out = []
    for i in range(count):
        t, p = (x - 0x8000000 for x in struct.unpack_from("<II", rom, table + 8 * i)); pal = colours(rom, p)
        im = Image.new("RGBA", (48, 48))
        for y in range(6):
            for x in range(6): im.paste(tile(rom, t + 32 * ((0 if y == 0 else 2 if y == 5 else 1) * 3 + (0 if x == 0 else 2 if x == 5 else 1)), pal), (8 * x, 8 * y))
        out.append(im)
    return out
def save(name, images):
    r = Image.new("RGBA", (49, 48 * len(images)))
    for i, im in enumerate(images): hollow(im); r.paste(im, (0, 48 * i)); r.putpixel((48, 48 * i), main_colour(im))
    r.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"../dual-screen-app/assets/{name}/frames.png"), optimize=True)
    return r
if __name__ == "__main__":
    korean = Path(os.environ["PLAYTOLEARN_KOREAN_ROM"]).read_bytes()
    options = frames(korean, 0x471EEC, 10)
    save("firered", options + [options[0].copy(), options[0].copy()])
