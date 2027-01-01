"""Draw assets/banner.gif, the pixel-art banner. Needs Pillow; run by hand when the art changes."""
import math
import random
from pathlib import Path

from PIL import Image

W, H, SCALE, FRAMES = 320, 100, 4, 30
OUT = Path(__file__).resolve().parent.parent / "assets" / "banner.gif"


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(ramp, t, x, y):
    """Pick from a colour ramp at position t (0..1) with ordered dithering."""
    f = max(0, min(t, 0.9999)) * (len(ramp) - 1)
    return ramp[int(f) + (f % 1 > (BAYER[y % 4][x % 4] + 0.5) / 16)]


SKY = [rgb(c) for c in ("#0d1117", "#11142a", "#1a1840", "#2a1f5c", "#40296f")]
PLANET = [rgb(c) for c in ("#3a1d4f", "#6b2d63", "#a8456a", "#e0705f", "#ffb36b")]
SMALL = [rgb(c) for c in ("#1b2a55", "#2b4a8c", "#4f86c6", "#9ad1ea")]
GREENS = [rgb(c) for c in ("#26a641", "#2fbd4a", "#39d353")]
SHINE, EMPTY = rgb("#a6f5b0"), rgb("#1d2145")

FONT = {
    "P": "####. #...# #...# ####. #.... #.... #....",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "G": ".###. #...# #.... #.### #...# #...# .###.",
    "L": "#.... #.... #.... #.... #.... #.... #####",
}

CAT = """
....KK............KK....
...KWWK..........KWWK...
...KWPWK........KWPWK...
...KWPPWKKKKKKKKWPPWK...
...KWWWWWWWWWWWWWWWWK...
..KWWWWWWWWWWWWWWWWWWK..
..KWWKKKKKKKKKKKKKKWWK..
.KWWKNNNNNNNNNNNNNNKWWK.
.KWKNSSNNNNNNNNNNNNNKWK.
.KWKNSNNNNNNNNNNNNNNKWK.
.KWKNNNEENNNNNNEENNNKWK.
.KWKNNNEENNNNNNEENNNKWK.
.KWKNNNEENNNNNNEENNNKWK.
.KWKNNNNNNNPPNNNNNNNKWK.
.KWWKNNNNNMNNMNNNNNKWWK.
..KWWKKKKKKKKKKKKKKWWK..
...KwwWWWWWWWWWWWWwwK...
....KKKwwwwwwwwwwKKK....
...KWWKWWWWWWWWWWKWWK...
..KWWWKWWGGGWWRWWKWWWK..
..KWWKKWWGGGWWBWWKKWWK..
..KKK.KWWWWWWWWWWK.KKK..
......KwWWWWWWWWwK......
......KWWWKKKKWWWK......
......KwwwK..KwwwK......
......KKKKK..KKKKK......
""".split()
CAT_COLORS = {k: rgb(v) for k, v in {
    "K": "#0d1117", "W": "#eef2fa", "w": "#a9b4cf", "N": "#1b2240", "S": "#5b6ba3", "E": "#7ee787",
    "P": "#ff9bb3", "M": "#5b6ba3", "G": "#39d353", "R": "#ff6b6b", "B": "#58a6ff"}.items()}
TAIL = [[(0, 0), (1, 0), (2, -1), (3, -2), (3, -3), (4, -4), (4, -5)],
        [(0, 0), (1, 0), (2, 0), (3, -1), (4, -2), (5, -3), (5, -4)],
        [(0, 0), (1, 0), (2, 0), (3, 0), (4, -1), (5, -1), (6, -2)]]


def backdrop():
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            haze = 0.16 * math.sin(x / 46 + y / 19) + 0.10 * math.sin(x / 17 - y / 11)
            px[x, y] = dither(SKY, (y / H) ** 1.5 * 0.85 + haze * (y / H), x, y)
    return im


def ball(px, cx, cy, r, ramp, band=0.0):
    for y in range(max(0, cy - r), min(H, cy + r + 1)):
        for x in range(max(0, cx - r), min(W, cx + r + 1)):
            dx, dy = (x - cx) / r, (y - cy) / r
            if dx * dx + dy * dy <= 1:
                light = 0.62 - 0.5 * dx - 0.55 * dy - 0.25 * (dx * dx + dy * dy)
                px[x, y] = dither(ramp, light + band * math.sin(dy * 16 + dx * 2), x, y)


def ring(px, cx, cy, rx, ry, r, color):
    for a in range(0, 720):
        x, y = cx + rx * math.cos(a * math.pi / 360), cy + ry * math.sin(a * math.pi / 360)
        behind = math.sin(a * math.pi / 360) < 0 and (x - cx) ** 2 + (y - cy) ** 2 <= r * r
        if not behind:
            px[round(x), round(y - (x - cx) * 0.25)] = color


def frame(n, base, stars, cells):
    im = base.copy()
    px = im.load()
    for x, y, phase, big in stars:
        glow = math.sin(2 * math.pi * (n / FRAMES + phase))
        c = rgb("#ffffff" if glow > 0.3 else "#a9b4e0" if glow > -0.5 else "#5b6090")
        px[x, y] = c
        if big and glow > 0.3:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px[x + dx, y + dy] = rgb("#8f9be0")
    if n < 9:  # shooting star
        for k in range(9):
            x, y = 96 + n * 15 - k * 2, 5 + n * 2 - k // 4
            if 0 <= x < W and 0 <= y < H:
                px[x, y] = rgb("#ffffff" if k < 2 else "#a9b4e0" if k < 5 else "#5b6090")
    ball(px, 20, 84, 9, SMALL)
    ring(px, 20, 84, 15, 4, 9, rgb("#ffd59e"))
    ball(px, 277, 128, 52, PLANET, 0.10)
    sweep = n * 2.6 - 12  # a band of light runs along the name
    for col, row, lit, shade in cells:
        color = EMPTY if not lit else SHINE if abs(col + row * 0.5 - sweep) < 1.3 else GREENS[shade]
        for dy in range(4):
            for dx in range(4):
                px[18 + col * 5 + dx, 31 + row * 5 + dy] = color
    x0, y0 = 265, 51
    for dx, dy in TAIL[[0, 1, 2, 1][(n // 4) % 4]]:
        for a, b in ((0, 0), (0, 1)):
            px[x0 + 18 + dx, y0 + 22 + dy + b] = CAT_COLORS["W" if b == 0 else "w"]
    blink = n in (17, 18)
    for y, row in enumerate(CAT):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "E" and blink and y != 12:
                ch = "N"
            px[x0 + x, y0 + y] = CAT_COLORS[ch]
    return im


def main():
    assert {len(r) for r in CAT} == {24}
    rnd = random.Random(7)
    lit = {(i * 6 + c, r) for i, ch in enumerate("PREYGLE")
           for r, line in enumerate(FONT[ch].split()) for c, v in enumerate(line) if v == "#"}
    cells = [(c, r, (c, r) in lit, rnd.choice((0, 1, 2, 2))) for c in range(-2, 44) for r in range(7)
             if (c, r) in lit or 0 <= c <= 40 or rnd.random() < 0.45]
    stars = [(rnd.randrange(2, W - 2), rnd.randrange(2, H - 2), rnd.random(), rnd.random() < 0.16) for _ in range(130)]
    stars = [s for s in stars if not (5 < s[0] < 242 and 28 < s[1] < 68)]  # keep the name clean
    base = backdrop()
    frames = [frame(n, base, stars, cells) for n in range(FRAMES)]
    sheet = Image.new("RGB", (W, H * FRAMES))
    for n, f in enumerate(frames):
        sheet.paste(f, (0, n * H))
    pal = sheet.quantize(64, dither=Image.Dither.NONE)
    big = [f.quantize(palette=pal, dither=Image.Dither.NONE).resize((W * SCALE, H * SCALE), Image.NEAREST) for f in frames]
    big[0].save(OUT, save_all=True, append_images=big[1:], duration=110, loop=0, optimize=False)
    print(OUT.name, big[0].size, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
