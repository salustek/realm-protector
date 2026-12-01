"""Pixel-art sprite generator (pure python, no PIL). Usage: python3 gen.py OUTDIR"""
import math, os, random, struct, sys, zlib

def H(s, a=255):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16), a)

O = H('#16131f')
ST = [H('#1f2433'), H('#313850'), H('#47526d'), H('#687896'), H('#a3b4cc')]
RU = [H('#4a2a20'), H('#7a3e2a'), H('#a8582f'), H('#cf7d45')]
OR, OR2 = H('#f08a24'), H('#ffb347')
YE, YE2, GD = H('#ffd84a'), H('#fff3a6'), H('#c98a1a')
CY = [H('#155a73'), H('#22a6c4'), H('#5fe3f2'), H('#c8fbff')]
GR = [H('#1f3a17'), H('#3d6b24'), H('#6aa432'), H('#a6dc58')]
RED, RED2, CRIM, CRIM2 = H('#ff3b3b'), H('#ffb0a0'), H('#8e1e3a'), H('#c23552')
DI = [H('#2a1c14'), H('#46301f'), H('#674630'), H('#8a6143')]
SK, SK2 = H('#e3a57a'), H('#b9744f')
CON = [H('#3a3a44'), H('#55555f'), H('#76747c'), H('#9a97a0')]
WIN = H('#121c2a')
PU = [H('#2a0f3d'), H('#5b1f8a'), H('#9a3fe0'), H('#e0a6ff')]
WOOD = [H('#3e2617'), H('#6b4226'), H('#93613a')]

def A(c, a):
    return (c[0], c[1], c[2], a)


class C:
    def __init__(s, w, h, seed=1):
        s.w, s.h = w, h
        s.p = [[None] * w for _ in range(h)]
        s.r = random.Random(seed)

    def get(s, x, y):
        return s.p[y][x] if 0 <= x < s.w and 0 <= y < s.h else None

    def px(s, x, y, c):
        if c is None or not (0 <= x < s.w and 0 <= y < s.h):
            return
        cur = s.p[y][x]
        if c[3] < 255 and cur is not None:  # alpha blend onto existing pixel
            a = c[3] / 255
            c = tuple(round(c[i] * a + cur[i] * (1 - a)) for i in range(3)) + (max(cur[3], c[3]),)
        s.p[y][x] = c

    def rect(s, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                s.px(xx, yy, c)

    def line(s, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        e = dx + dy
        while True:
            s.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * e
            if e2 >= dy:
                e += dy; x0 += sx
            if e2 <= dx:
                e += dx; y0 += sy

    def ell(s, cx, cy, rx, ry, c, ymax=None):
        for y in range(cy - ry - 1, cy + ry + 2):
            if ymax is not None and y > ymax:
                continue
            for x in range(cx - rx - 1, cx + rx + 2):
                if ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1:
                    s.px(x, y, c)

    def ring(s, cx, cy, rx, ry, c, t=1.0):
        for y in range(cy - ry - 1, cy + ry + 2):
            for x in range(cx - rx - 1, cx + rx + 2):
                d = ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2
                if 1 - t * 2 / max(rx, ry) <= d <= 1:
                    s.px(x, y, c)

    def poly(s, pts, c):
        n = len(pts)
        for y in range(int(min(p[1] for p in pts)), int(max(p[1] for p in pts)) + 1):
            yc, xs = y + .5, []
            for i in range(n):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(math.ceil(a - .5), math.floor(b - .5) + 1):
                    s.px(x, y, c)

    def cyl(s, x, y, w, h, ramp):
        """vertical cylinder: light on the left, dark on the right"""
        for i in range(w):
            s.rect(x + i, y, 1, h, ramp[min(len(ramp) - 1, int(i / w * len(ramp)))])

    def panel(s, x, y, w, h, base, hi, lo, rivets=None):
        s.rect(x, y, w, h, base)
        s.rect(x, y, w, 1, hi)
        s.rect(x, y, 1, h, hi)
        s.rect(x, y + h - 1, w, 1, lo)
        s.rect(x + w - 1, y, 1, h, lo)
        if rivets:
            for rx, ry in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
                s.px(rx, ry, rivets)

    def speckle(s, x, y, w, h, target, c, prob):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if s.get(xx, yy) == target and s.r.random() < prob:
                    s.px(xx, yy, c)

    def hazard(s, x, y, w, h, a=YE, b=O, period=4):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                s.px(xx, yy, a if ((xx + yy) // (period // 2)) % 2 == 0 else b)

    def grid(s, rows, pal, ox=0, oy=0, flip=False):
        for j, row in enumerate(rows):
            if flip:
                row = row[::-1]
            for i, ch in enumerate(row):
                if ch in pal:
                    s.px(ox + i, oy + j, pal[ch])

    def outline(s, c=O):
        solid = [[v is not None and v[3] == 255 and v != c for v in row] for row in s.p]
        for y in range(s.h):
            for x in range(s.w):
                if s.p[y][x] is None and any(
                        0 <= x + dx < s.w and 0 <= y + dy < s.h and solid[y + dy][x + dx]
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    s.p[y][x] = c

    def flipped(s):
        n = C(s.w, s.h)
        n.p = [row[::-1] for row in s.p]
        return n

    def save(s, path, scale=1):
        raw = b''
        for row in s.p:
            line = b''.join(bytes(v if v else (0, 0, 0, 0)) * scale for v in row)
            raw += (b'\x00' + line) * scale
        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        with open(path, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', s.w * scale, s.h * scale, 8, 6, 0, 0, 0))
                    + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


SPRITES = {}

def sprite(name):
    def deco(fn):
        SPRITES[name] = fn
        return fn
    return deco

# ---------------------------------------------------------------- coins
COIN_PAL = {'O': O, 'Y': YE2, 'y': YE, 'g': GD}
COIN_FRAMES = [
    [".OOOO.", "OYYyyO", "OYyygO", "OyyygO", "OygggO", ".OOOO."],
    ["..OO..", ".OYyO.", ".OYyO.", ".OygO.", ".OggO.", "..OO.."],
    ["..OO..", "..OO..", "..OO..", "..OO..", "..OO..", "..OO.."],
    ["..OO..", ".OyYO.", ".OyYO.", ".OgyO.", ".OggO.", "..OO.."],
]

@sprite('coin')
def _():
    c = C(6, 6); c.grid(COIN_FRAMES[0], COIN_PAL); return c

for _i in range(4):
    def _mk(i=_i):
        c = C(6, 6)
        pal = dict(COIN_PAL)
        if i == 2:
            pal['O'] = GD
            c.grid(["..O...", "..O...", "..O...", "..O...", "..O...", "..O..."], {'O': YE})
        c.grid(COIN_FRAMES[i], pal)
        return c
    SPRITES['coin_spin_%d' % _i] = _mk

# ---------------------------------------------------------------- cannon
@sprite('cannon_barrel')
def _():
    c = C(30, 8)
    c.rect(5, 2, 20, 1, ST[4]); c.rect(5, 3, 20, 1, ST[3]); c.rect(5, 4, 20, 1, ST[2]); c.rect(5, 5, 20, 1, ST[1])
    for bx in (10, 17):
        c.rect(bx, 1, 2, 6, ST[2]); c.rect(bx, 1, 2, 1, ST[3]); c.rect(bx, 6, 2, 1, ST[0])
    c.rect(24, 1, 5, 6, ST[1]); c.rect(24, 1, 5, 1, ST[3]); c.rect(24, 6, 5, 1, ST[0])
    c.px(26, 2, O); c.px(26, 5, O)
    c.ell(4, 4, 3, 3, ST[2]); c.ell(3, 3, 1, 1, ST[3]); c.px(4, 4, ST[0])
    c.outline()
    c.px(28, 3, OR2); c.px(28, 4, OR)
    return c

@sprite('cannon_base')
def _():
    c = C(32, 18)
    c.ell(16, 5, 5, 3, ST[2]); c.ell(15, 4, 2, 1, ST[3]); c.px(16, 5, O)
    c.poly([(6, 6), (26, 6), (29, 12), (3, 12)], ST[2])
    c.rect(6, 6, 20, 1, ST[3]); c.rect(4, 11, 24, 1, ST[1])
    c.hazard(5, 9, 22, 2)
    c.px(8, 7, OR); c.px(23, 7, CY[2])
    c.rect(2, 12, 28, 5, ST[0]); c.rect(3, 12, 26, 1, ST[1])
    for wx in (6, 12, 19, 25):
        c.ell(wx, 14, 2, 2, ST[2]); c.px(wx, 14, ST[3]); c.px(wx + 1, 15, ST[1])
    c.outline()
    return c

# ---------------------------------------------------------------- turrets
def turret(c, h, lvl):
    top = c.h - h
    base_y = c.h - 8
    c.poly([(5, base_y), (20, base_y), (23, c.h - 2), (2, c.h - 2)], ST[1])
    c.rect(5, base_y, 15, 1, ST[3])
    c.hazard(3, c.h - 5, 20, 2)
    col_top = top + 17
    c.cyl(8, col_top, 10, base_y - col_top, [ST[3], ST[2], ST[2], ST[1], ST[1], ST[0]])
    for y in range(col_top + 6, base_y - 2, 9):
        c.rect(7, y, 12, 2, ST[2]); c.rect(7, y, 12, 1, ST[3]); c.px(8, y + 1, O); c.px(17, y + 1, O)
    for y in range(col_top + 2, base_y - 1):
        c.px(13, y, CY[1] if (y // 2) % 3 == 0 else CY[0])
    c.panel(4, top + 5, 16, 13, ST[2], ST[3], ST[0])
    c.rect(5, top + 6, 2, 11, ST[3])
    c.rect(12, top + 9, 7, 3, O); c.rect(13, top + 10, 5, 1, CY[2]); c.px(17, top + 10, CY[3])
    if lvl >= 2:
        c.rect(4, top + 14, 16, 2, OR); c.rect(4, top + 15, 16, 1, RU[2])
        c.panel(2, top + 7, 4, 9, ST[1], ST[3], ST[0])
        for by in (top + 7, top + 12):
            c.rect(20, by, 5, 2, ST[1]); c.rect(20, by, 5, 1, ST[3])
    else:
        c.rect(20, top + 10, 5, 3, ST[1]); c.rect(20, top + 10, 5, 1, ST[3])
    c.rect(8, top + 1, 1, 4, ST[3])
    if lvl >= 2:
        c.rect(15, top + 2, 1, 3, ST[3])
    c.outline()
    c.px(8, top, RED)
    if lvl >= 2:
        c.px(15, top + 1, RED)
        c.px(24, top + 7, OR2); c.px(24, top + 12, OR2)
    else:
        c.px(24, top + 11, OR2)
    return c

SPRITES['turret'] = lambda: turret(C(26, 58), 58, 1)
SPRITES['turret_lvl2'] = lambda: turret(C(26, 66), 66, 2)

# ---------------------------------------------------------------- walls
@sprite('dirt_mound')
def _():
    c = C(30, 12, seed=3)
    c.ell(15, 11, 13, 8, DI[2], ymax=10)
    c.ell(12, 9, 8, 4, DI[3], ymax=6)
    c.rect(2, 9, 26, 2, DI[1])
    c.speckle(0, 0, 30, 11, DI[2], DI[1], .15)
    c.speckle(0, 0, 30, 11, DI[3], DI[2], .12)
    for x, y in ((8, 7), (18, 5), (22, 8)):
        c.px(x, y, CON[2]); c.px(x + 1, y, CON[1])
    c.rect(22, 0, 1, 5, WOOD[1])
    c.outline()
    c.rect(23, 0, 3, 2, OR); c.px(25, 1, RU[2])
    return c

@sprite('wall_lvl1')
def _():
    """scrap barricade"""
    c = C(34, 40, seed=7)
    for x0, y0, x1, y1 in ((7, 18, 3, 4), (14, 14, 13, 2), (22, 16, 26, 5), (28, 20, 31, 9)):
        c.line(x0, y0, x1, y1, ST[3]); c.line(x0 + 1, y0, x1 + 1, y1, ST[2])
    c.panel(4, 14, 26, 10, ST[1], ST[2], ST[0], ST[3])
    c.panel(2, 22, 14, 10, RU[1], RU[2], RU[0], RU[3])
    c.panel(14, 21, 18, 9, ST[2], ST[3], ST[1], ST[4])
    c.panel(3, 30, 28, 8, RU[1], RU[2], RU[0], RU[3])
    c.speckle(0, 0, 34, 40, RU[1], RU[0], .18)
    c.speckle(0, 0, 34, 40, ST[2], RU[1], .08)
    c.ell(23, 33, 3, 3, ST[0]); c.ell(23, 33, 1, 1, ST[2])
    c.hazard(16, 25, 12, 2)
    c.outline()
    return c

@sprite('holo_wall')
def _():
    c = C(34, 48)
    c.panel(1, 40, 32, 7, ST[1], ST[2], ST[0])
    c.hazard(2, 43, 30, 2)
    for px0 in (2, 26):
        c.cyl(px0 + 1, 6, 5, 34, [ST[3], ST[2], ST[1], ST[1], ST[0]])
        c.panel(px0, 2, 7, 5, ST[2], ST[3], ST[0])
        c.px(px0 + 3, 4, CY[2])
    c.outline()
    for y in range(7, 40):
        for x in range(8, 26):
            a = 190 if y % 3 == 0 else 110
            c.px(x, y, A(CY[2] if y % 3 == 0 else CY[1], a))
    for y in range(7, 40):
        c.px(8, y, A(CY[3], 200)); c.px(25, y, A(CY[3], 200))
        if (y // 2) % 3 == 0:
            c.px(7, y, CY[3]); c.px(26, y, CY[3])
    for i in range(10):
        c.px(12 + i, 36 - i * 3, A(CY[3], 170)); c.px(13 + i, 36 - i * 3, A(CY[3], 120))
    return c

@sprite('wall_lvl3')
def _():
    c = C(34, 56)
    c.panel(3, 11, 28, 40, ST[1], ST[2], ST[0])
    for y in range(20, 50, 10):
        c.rect(4, y, 26, 1, ST[0]); c.rect(4, y + 1, 26, 1, ST[2])
    for y in range(12, 50, 10):
        for x in (5, 28):
            c.px(x, y, ST[3]); c.px(x, y + 7, ST[3])
    c.cyl(3, 11, 3, 40, [ST[3], ST[2], ST[1]]); c.cyl(28, 11, 3, 40, [ST[2], ST[1], ST[0]])
    c.rect(13, 14, 8, 33, O)
    c.panel(1, 50, 32, 5, ST[1], ST[2], ST[0]); c.hazard(2, 52, 30, 2)
    for px0 in (3, 27):
        c.panel(px0, 3, 4, 8, ST[2], ST[3], ST[0])
    c.outline()
    for y in range(15, 46):
        c.px(14, y, CY[0]); c.px(19, y, CY[0])
        for x in (15, 16, 17, 18):
            c.px(x, y, CY[2] if (y + x) % 4 == 0 else CY[1])
    for y in range(4, 11):
        for x in range(7, 27):
            c.px(x, y, A(CY[2] if y % 2 == 0 else CY[1], 150))
    c.px(5, 4, CY[3]); c.px(28, 4, CY[3])
    return c

@sprite('wall_lvl4')
def _():
    c = C(34, 64)
    c.rect(2, 16, 30, 42, ST[1])
    for row, y in enumerate(range(16, 57, 5)):
        off = 0 if row % 2 == 0 else 4
        for x in range(2 - off, 32, 8):
            x0, w = max(x, 2), min(x + 8, 32) - max(x, 2)
            if w > 1:
                c.panel(x0, y, w, 5, ST[2] if (row + x) % 3 else ST[1], ST[3], ST[0])
    for mx in (2, 13, 25):
        c.panel(mx, 9, 7 if mx != 13 else 8, 8, ST[2], ST[3], ST[0], ST[4])
    c.rect(2, 16, 30, 1, ST[3])
    c.ell(16, 34, 6, 6, ST[0]); c.ell(16, 34, 5, 5, O)
    c.panel(1, 57, 32, 6, ST[1], ST[2], ST[0]); c.hazard(2, 59, 30, 2)
    c.outline()
    c.ell(16, 34, 4, 4, CY[1]); c.ell(16, 34, 2, 2, CY[2]); c.px(15, 33, CY[3]); c.px(16, 34, CY[3])
    for x in (5, 16, 28):
        c.px(x, 11, CY[2])
    for y in range(0, 10):
        for x in range(1, 33):
            d = ((x - 16.5) / 16) ** 2 + ((y - 10) / 9.5) ** 2
            if .78 <= d <= 1:
                c.px(x, y, A(CY[3] if d > .92 else CY[2], 170))
            elif d < .78 and y > 2:
                c.px(x, y, A(CY[1], 40))
    return c

# ---------------------------------------------------------------- props
@sprite('scrap_pile')
def _():
    c = C(32, 18, seed=11)
    c.ell(16, 17, 14, 11, ST[0], ymax=16)
    c.speckle(0, 0, 32, 17, ST[0], ST[1], .35)
    c.speckle(0, 0, 32, 17, ST[0], RU[0], .2)
    c.poly([(5, 13), (14, 8), (16, 11), (7, 16)], ST[2]); c.line(5, 13, 14, 8, ST[3])
    c.poly([(17, 6), (25, 9), (24, 12), (16, 9)], RU[1]); c.line(17, 6, 25, 9, RU[2])
    c.ell(21, 13, 3, 3, ST[2])
    for dx, dy in ((0, -4), (4, 0), (0, 4), (-4, 0), (3, -3), (3, 3), (-3, 3), (-3, -3)):
        c.px(21 + dx, 13 + dy, ST[2])
    c.ell(21, 13, 1, 1, ST[0]); c.px(20, 11, ST[3])
    c.rect(9, 3, 2, 8, RU[2]); c.rect(9, 3, 1, 8, RU[3])
    c.ell(27, 14, 2, 2, ST[1])
    c.outline()
    c.px(13, 12, CY[2]); c.px(6, 15, OR)
    return c

@sprite('broken_building')
def _():
    c = C(48, 28, seed=5)
    tops = []
    for x in range(2, 46):
        t = 3 + (x - 2) // 7 * 2 if x < 22 else 10 + c.r.randint(0, 3) + (x - 22) // 6
        tops.append(t)
        c.rect(x, t, 1, 26 - t, CON[1])
    c.speckle(0, 0, 48, 28, CON[1], CON[0], .12)
    for x in range(2, 46):
        c.px(x, tops[x - 2], CON[3])
    c.rect(2, 3, 2, 23, CON[2]); c.rect(21, 3, 1, 23, CON[0])
    for wx, wy in ((6, 8), (13, 8), (6, 16), (13, 16), (27, 16), (35, 18)):
        c.rect(wx, wy, 4, 5, WIN); c.rect(wx, wy + 5, 4, 1, CON[3]); c.px(wx, wy, ST[1])
    c.line(15, 22, 19, 14, CON[0]); c.line(31, 24, 34, 20, CON[0])
    for x0, y0, x1, y1 in ((25, 12, 24, 6), (31, 12, 33, 7), (40, 14, 43, 10), (9, 5, 8, 1)):
        c.line(x0, y0, x1, y1, RU[2])
    c.rect(1, 25, 46, 2, CON[0])
    for x in range(0, 48, 3):
        c.px(x + c.r.randint(0, 1), 24, CON[2])
    c.outline()
    c.px(29, 18, OR)  # a faint light in one window
    return c

@sprite('coin_factory')
def _():
    c = C(56, 62, seed=9)
    c.cyl(38, 3, 8, 20, [ST[3], ST[2], ST[1], ST[0]])
    c.rect(37, 3, 10, 2, ST[3]); c.rect(37, 10, 10, 2, RU[1])
    c.poly([(3, 25), (28, 10), (53, 25)], ST[2])
    c.line(3, 25, 28, 10, ST[4]); c.line(28, 10, 53, 25, ST[0])
    c.rect(6, 25, 44, 34, RU[1])
    for y in range(26, 58, 3):
        for x in range(6 + (y // 3 % 2) * 3, 50, 6):
            c.rect(x, y, 5, 2, RU[2] if (x + y) % 5 else RU[3])
    c.rect(6, 25, 44, 2, ST[1])
    for wx in (10, 37):
        c.panel(wx - 1, 31, 11, 10, ST[1], ST[3], ST[0])
        c.rect(wx, 32, 9, 8, OR); c.rect(wx, 32, 9, 3, YE); c.rect(wx + 4, 32, 1, 8, ST[0]); c.rect(wx, 36, 9, 1, ST[0])
    c.panel(21, 42, 14, 17, ST[1], ST[3], ST[0])
    c.rect(23, 44, 10, 15, ST[0]); c.rect(28, 44, 1, 15, O)
    c.rect(22, 40, 12, 1, OR2)
    c.ell(28, 20, 5, 5, GD); c.ell(28, 20, 4, 4, YE); c.rect(28, 17, 1, 7, GD); c.px(26, 18, YE2); c.px(27, 17, YE2)
    c.rect(4, 58, 48, 3, CON[1]); c.rect(4, 58, 48, 1, CON[2])
    for gx, gy in ((13, 50),):
        c.ell(gx, gy, 3, 3, ST[2]); c.ell(gx, gy, 1, 1, ST[0])
        for dx, dy in ((0, -4), (4, 0), (0, 4), (-4, 0)):
            c.px(gx + dx, gy + dy, ST[2])
    c.outline()
    c.rect(39, 1, 6, 1, OR); c.px(41, 0, A(CON[3], 150)); c.px(43, 0, A(CON[3], 110))
    return c

@sprite('crashed_ship')
def _():
    c = C(130, 50, seed=4)
    hull = [(3, 36), (26, 24), (60, 19), (112, 18), (124, 24), (124, 38), (100, 43), (22, 44)]
    c.fin = c.poly([(62, 20), (78, 3), (82, 3), (86, 20)], ST[1])
    c.line(62, 20, 78, 3, ST[3]); c.rect(78, 3, 4, 1, ST[3])
    c.poly(hull, ST[2])
    for x in range(c.w):
        ys = [y for y in range(c.h) if c.get(x, y) == ST[2]]
        if ys:
            top, bot = ys[0], ys[-1]
            c.px(x, top, ST[4]); c.px(x, top + 1, ST[3]); c.px(x, top + 2, ST[3])
            for y in range(bot - 4, bot + 1):
                c.px(x, y, ST[1] if y < bot - 1 else ST[0])
    c.rect(48, 30, 66, 2, OR); c.speckle(48, 30, 66, 2, OR, ST[2], .25)
    for x in (48, 70, 94):
        c.line(x, 21, x - 3, 41, ST[1])
    for x in range(30, 120, 6):
        c.px(x, 35, ST[3])
    c.poly([(16, 31), (32, 24), (46, 23), (43, 30)], CY[0])
    c.poly([(19, 30), (32, 25), (44, 24), (41, 29)], CY[1])
    c.line(28, 28, 33, 25, CY[3]); c.line(31, 28, 36, 25, CY[2])
    c.rect(118, 23, 9, 17, ST[0]); c.rect(117, 23, 1, 17, ST[1])
    for y in range(25, 38):
        c.px(124, y, RU[1]); c.px(125, y, RU[0])
    for hx, hy, rx, ry in ((82, 34, 4, 3), (104, 27, 3, 2), (38, 37, 2, 2)):
        c.ell(hx, hy, rx + 1, ry + 1, RU[1]); c.ell(hx, hy, rx, ry, O)
    c.speckle(0, 0, 40, 50, ST[2], CON[0], .25)
    c.speckle(0, 0, 40, 50, ST[3], CON[1], .2)
    c.ell(64, 52, 64, 9, DI[2], ymax=48)
    c.ell(14, 46, 14, 5, DI[3], ymax=48)
    c.speckle(0, 38, 130, 12, DI[2], DI[1], .2)
    c.speckle(0, 38, 130, 12, DI[3], DI[2], .2)
    c.outline()
    c.px(124, 30, OR); c.px(125, 33, OR2)
    for i, (sx, sy) in enumerate(((84, 29), (86, 26), (83, 23), (87, 20))):
        c.ell(sx, sy, 1 + i // 2, 1 + i // 2, A(CON[2], 150 - i * 30))
    return c

def dome(c, oy, lvl):
    cx, cy, rx, ry = 75, 60 + oy, 70, 57
    r = c.r
    for y in range(cy - ry, cy + 1):
        hw = (rx + .5) * math.sqrt(max(0, 1 - ((y - cy) / (ry + .5)) ** 2))
        for x in range(math.ceil(cx - hw), math.floor(cx + hw) + 1):
            u = (x - cx) / max(hw, .1)
            v = (cy - y) / ry
            def mer(xx):
                return math.floor(math.asin(max(-1, min(1, (xx - cx) / max(hw, .1)))) / (math.pi / 2) * 7)
            def lat(yy):
                return math.floor(math.asin(min(1, (cy - yy) / ry)) / (math.pi / 2) * 6)
            on_line = mer(x) != mer(x + 1) or lat(y) != lat(y + 1)
            shade = -u * .6 + v * .5
            base = ST[2] if shade > .35 else ST[1] if shade > -.25 else ST[0]
            col = ST[3] if on_line else base
            c.px(x, y, col)
    # tint some panels as glass / lit windows
    cells = {}
    for y in range(cy - ry, cy + 1):
        for x in range(c.w):
            if c.get(x, y) in (ST[0], ST[1], ST[2]):
                hw = (rx + .5) * math.sqrt(max(0, 1 - ((y - cy) / (ry + .5)) ** 2))
                key = (math.floor(math.asin(max(-1, min(1, (x - cx) / max(hw, .1)))) / (math.pi / 2) * 7),
                       math.floor(math.asin(min(1, (cy - y) / ry)) / (math.pi / 2) * 6))
                cells.setdefault(key, []).append((x, y))
    keys = sorted(cells)
    glass = set(r.sample(keys, len(keys) // 4))
    lit = set(r.sample([k for k in keys if k[1] == 0 and abs(k[0]) < 6], 3 if lvl == 1 else 5))
    for k in keys:
        for x, y in cells[k]:
            if k in lit:
                c.px(x, y, YE if y < cy - 3 else GD)
            elif k in glass:
                c.px(x, y, CY[0])
    # door
    c.panel(65, cy - 20, 20, 19, ST[2], ST[3], ST[0])
    c.rect(67, cy - 16, 16, 16, ST[0]); c.rect(75, cy - 16, 1, 16, O)
    c.rect(67, cy - 18, 16, 1, CY[2])
    c.rect(62, cy - 2, 26, 2, ST[3])
    # base ring
    c.panel(1, cy - 2, 148, 8, ST[1], ST[2], ST[0])
    if lvl >= 2:
        c.rect(1, cy - 2, 148, 1, YE); c.rect(1, cy - 1, 148, 1, GD)
    for i, x in enumerate(range(6, 146, 12)):
        if not 60 < x < 90:
            c.rect(x, cy + 2, 2, 1, CY[2] if i % 2 else OR)
    if lvl >= 2:
        c.cyl(73, 2, 4, cy - ry - 1, [ST[3], ST[2], ST[1], ST[0]])
        c.rect(70, cy - ry - 2, 10, 3, ST[2]); c.rect(70, cy - ry - 2, 10, 1, ST[3])
        for y in (5, 9):
            c.rect(72, y, 6, 1, ST[3])
        for pxo in (8, 140):
            c.rect(pxo, cy - 34, 2, 32, ST[3])
            c.rect(pxo + (2 if pxo < 75 else -8), cy - 33, 8, 14, CRIM)
            c.rect(pxo + (2 if pxo < 75 else -8), cy - 33, 8, 2, YE)
            fx = pxo + (5 if pxo < 75 else -5)
            c.ell(fx, cy - 26, 2, 2, YE)
    c.outline()
    # glass reflection arc
    for y in range(cy - ry, cy):
        for x in range(c.w):
            d = math.hypot((x - 52) / 1.2, y - (cy - 30))
            if 26 <= d <= 29 and x < 70 and y < cy - 20 and c.get(x, y) is not None and c.get(x, y) != O:
                c.px(x, y, A(CY[3], 70))
    if lvl >= 2:
        c.px(75, 1, RED); c.px(74, 1, RED2)

SPRITES['dome'] = lambda: (lambda c: (dome(c, 0, 1), c)[1])(C(150, 68, seed=21))
SPRITES['dome_lvl2'] = lambda: (lambda c: (dome(c, 12, 2), c)[1])(C(150, 80, seed=21))

@sprite('merchant_drone')
def _():
    c = C(34, 22)
    c.line(14, 12, 13, 15, ST[3]); c.line(20, 12, 21, 15, ST[3])
    c.panel(10, 15, 14, 6, WOOD[1], WOOD[2], WOOD[0])
    c.rect(11, 17, 12, 1, WOOD[0])
    c.rect(4, 4, 26, 2, ST[1]); c.rect(4, 4, 26, 1, ST[2])
    c.rect(3, 2, 3, 4, ST[2]); c.rect(28, 2, 3, 4, ST[2])
    c.ell(17, 8, 7, 5, ST[2]); c.ell(15, 6, 4, 2, ST[3]); c.rect(11, 11, 13, 2, ST[1])
    c.ell(21, 8, 2, 2, O)
    c.outline()
    c.px(21, 8, CY[2]); c.px(20, 7, CY[3]); c.px(22, 8, CY[1])
    c.ell(17, 18, 2, 2, YE); c.px(17, 18, GD); c.px(16, 17, YE2)
    for x0 in (0, 25):
        for x in range(x0, x0 + 9):
            c.px(x, 1, A(ST[4], 150 if (x - x0) % 3 else 220))
    c.px(17, 2, RED)
    return c

def stand(c, kind):
    awn = (OR, ST[4]) if kind == 'tool' else (CRIM2, ST[1])
    for px0 in (3, 34):
        c.cyl(px0, 10, 3, 42, [ST[3], ST[2], ST[1]])
    for x in range(1, 39):
        stripe = awn[0] if (x // 4) % 2 == 0 else awn[1]
        dep = 6 + (2 if x % 4 in (1, 2) else 1)
        c.rect(x, 5, 1, dep + 1, stripe)
    c.rect(2, 3, 36, 2, ST[2]); c.rect(2, 3, 36, 1, ST[3])
    c.rect(6, 17, 28, 1, ST[3])
    if kind == 'tool':
        # wrench
        c.rect(10, 18, 2, 12, ST[3]); c.rect(9, 28, 4, 3, ST[3]); c.px(10, 30, O)
        c.rect(9, 18, 4, 2, ST[3]); c.px(10, 18, O)
        # hammer
        c.rect(18, 18, 2, 13, WOOD[2]); c.rect(15, 18, 8, 4, ST[2]); c.rect(15, 18, 8, 1, ST[3])
        # saw
        c.poly([(25, 18), (31, 18), (31, 30), (25, 22)], ST[3]); c.rect(30, 18, 2, 6, WOOD[1])
        for y in range(20, 30, 2):
            c.px(26 + (y - 18) // 3, y, ST[1])
    else:
        for i, x in enumerate((9, 20)):
            c.line(x, 30, x + 7, 19, ST[0]); c.line(x + 1, 30, x + 8, 19, ST[1]); c.line(x + 1, 31, x + 8, 20, ST[0])
            c.rect(x + 3, 24, 3, 2, ST[2])
        c.rect(30, 19, 2, 11, CY[2]); c.rect(30, 19, 1, 11, CY[3]); c.rect(29, 29, 4, 1, ST[2]); c.rect(30, 30, 2, 3, WOOD[1])
    c.panel(2, 38, 36, 9, WOOD[1], WOOD[2], WOOD[0])
    c.rect(2, 37, 36, 2, ST[3]); c.rect(2, 38, 36, 1, ST[2])
    for x in range(6, 36, 8):
        c.rect(x, 39, 1, 8, WOOD[0])
    if kind == 'tool':
        c.rect(14, 34, 5, 3, ST[2]); c.rect(22, 33, 6, 4, RU[1]); c.rect(22, 33, 6, 1, RU[2])
    else:
        c.rect(12, 33, 6, 4, GR[1]); c.rect(12, 33, 6, 1, GR[2]); c.rect(23, 34, 7, 3, ST[1]); c.px(25, 35, RED)
    c.outline()
    c.px(29 if kind == 'tool' else 31, 34, YE)

SPRITES['tool_stand'] = lambda: (lambda c: (stand(c, 'tool'), c)[1])(C(40, 54))
SPRITES['weapon_stand'] = lambda: (lambda c: (stand(c, 'weapon'), c)[1])(C(40, 54))

@sprite('rift_portal')
def _():
    c = C(40, 56, seed=13)
    c.ell(20, 29, 13, 23, PU[0])
    c.ell(20, 29, 10, 19, PU[1])
    c.ell(20, 30, 6, 14, PU[2])
    for i in range(70):
        a = i * .5
        rr = 1 - i / 70
        x = int(20 + math.cos(a) * 9 * rr)
        y = int(30 + math.sin(a) * 18 * rr)
        c.px(x, y, PU[3])
    c.ell(20, 30, 2, 5, PU[3])
    for side in (-1, 1):
        x0 = 20 + side * 15
        for y in range(6, 52, 1):
            jag = 1 if (y * 7 + side) % 5 == 0 else 0
            c.rect(x0 - 2 + (jag if side < 0 else 0), y, 4 - jag, 1, CON[1])
        for y in range(8, 50, 7):
            c.rect(x0 - 2, y, 4, 1, CON[2])
        c.px(x0, 12, PU[3]); c.px(x0, 30, PU[3])
    c.rect(2, 51, 36, 3, DI[2]); c.speckle(2, 51, 36, 3, DI[2], DI[1], .3)
    c.outline()
    for _ in range(14):
        x, y = c.r.randint(2, 37), c.r.randint(1, 50)
        if c.get(x, y) is None:
            c.px(x, y, A(PU[3], 200))
    return c

# ---------------------------------------------------------------- characters
NPC_TOP = [
    "..............",
    "..............",
    "..............",
    ".....hhhh.....",
    "....hhhhhh....",
    "....hsssess...",
    "....hsssss....",
    ".....SsssS....",
    "....cccccc....",
    "...ccccCcc....",
    "...ccccCcc....",
    "...ccccCcc....",
    "....cccCcc....",
    "....bbbsbb....",
    "....pppppp....",
]
NPC_LEGS = [
    ["....pp..pp....", "...pp....pp...", "...pp....pp...", "..ff.....fff..", ".............."],
    [".....pppp.....", ".....pppp.....", ".....pppp.....", ".....fffff....", ".............."],
]

NPCS = {
    'villager': dict(h=DI[2], s=SK, S=SK2, e=O, c=H('#8a6b4a'), C=H('#6b4f35'), b=DI[1], p=H('#4a3a2e'), f=H('#2a2028')),
    'vagrant': dict(h=H('#5a5560'), s=SK2, S=H('#8e5a40'), e=O, c=H('#6e6a74'), C=H('#4e4b55'), b=H('#3d3a42'),
                    p=H('#3d3a42'), f=H('#2a2028')),
    'builder': dict(h=DI[1], s=SK, S=SK2, e=O, c=H('#2f4f7a'), C=H('#24395a'), b=OR, p=H('#2f4f7a'), f=H('#2a2028')),
    'guard': dict(h=ST[2], s=SK, S=SK2, e=O, c=H('#2f5fa8'), C=H('#23467d'), b=ST[0], p=ST[1], f=O),
}

def npc(kind, frame):
    c = C(14, 20, seed=frame + 1)
    pal = NPCS[kind]
    c.grid(NPC_TOP + NPC_LEGS[frame], pal)
    if kind == 'builder':
        c.grid(["....yyyy......", "...yyyyyyy...."], {'y': YE}, 0, 3)
        c.px(4, 3, YE2); c.rect(3, 4, 8, 1, GD)
        for x, y in ((8, 12), (9, 11), (10, 10)):
            c.px(x, y, WOOD[2])
        c.rect(10, 8, 2, 2, ST[3])
    elif kind == 'guard':
        c.rect(4, 3, 6, 2, ST[2]); c.rect(5, 2, 4, 1, ST[3]); c.px(5, 3, ST[4])
        c.rect(7, 5, 3, 1, CY[2]); c.px(10, 5, CY[1])
        c.rect(5, 11, 8, 2, ST[0]); c.rect(6, 11, 6, 1, ST[2]); c.px(12, 11, ST[3]); c.rect(4, 12, 2, 2, WOOD[1])
        c.px(3, 9, ST[3]); c.px(9, 9, ST[3])
    elif kind == 'vagrant':
        c.rect(4, 4, 1, 4, pal['h']); c.rect(5, 3, 5, 1, pal['h']); c.px(10, 4, pal['h']); c.px(4, 8, pal['h'])
        c.px(5, 10, RU[1]); c.px(6, 10, RU[1]); c.px(8, 12, RU[2])
        c.px(3, 14, pal['c']); c.px(9, 14, pal['C'])
    elif kind == 'villager':
        c.px(9, 3, DI[3]); c.px(7, 9, RU[2])
    c.outline()
    return c

for _k in NPCS:
    for _f in (0, 1):
        SPRITES['npc_%s_%d' % (_k, _f)] = (lambda k=_k, f=_f: npc(k, f))

ENEMY = [
    [
        "..............",
        "..............",
        "..............",
        "......G.......",
        "....G.gg.G....",
        "....gggggg....",
        "...gLggggggg..",
        "...gLggRggRg..",
        "...gggggggggg.",
        "...gggMMMMMg..",
        "...ggMwMwMgg..",
        "....ggggggg...",
        "...DgggggggD..",
        "..DD.ggggg.DD.",
        "..w..gDggg..w.",
        ".....ggggg....",
        ".....DgggD....",
        ".....DD.DD....",
        "....DD...DD...",
        "..............",
    ],
    [
        "..............",
        "..............",
        "..............",
        "..............",
        "......G.......",
        "....G.gg.G....",
        "...gggggggg...",
        "...gLggRggRg..",
        "...gLgggggggg.",
        "...ggMMMMMMg..",
        "...ggMwMwMgg..",
        "..DgggggggggD.",
        ".D..ggggggg..D",
        ".w..gggDggg..w",
        ".....ggggg....",
        ".....ggggg....",
        ".....DgggD....",
        "......DDD.....",
        ".....DD.DD....",
        "..............",
    ],
]
ENEMY_PAL = {'g': GR[1], 'G': GR[2], 'L': GR[3], 'D': GR[0], 'R': RED, 'M': O, 'w': CON[3]}

for _f in (0, 1):
    def _mk(f=_f):
        c = C(14, 20)
        c.grid(ENEMY[f], ENEMY_PAL)
        c.speckle(0, 0, 14, 20, GR[1], GR[2], .12)
        c.outline()
        return c
    SPRITES['enemy_%d' % _f] = _mk

def brute(frame):
    c = C(24, 28, seed=3 + frame)
    b = frame  # bob
    lx = (6, 14) if frame == 0 else (8, 12)
    for x in lx:
        c.rect(x, 20, 4, 6, GR[0]); c.rect(x - 1, 25, 6, 2, ST[1])
    c.ell(12, 15 + b, 8, 7, GR[1]); c.ell(10, 13 + b, 5, 4, GR[2]); c.ell(13, 18 + b, 4, 3, GR[2])
    c.speckle(0, 0, 24, 28, GR[1], GR[0], .12)
    c.panel(3, 8 + b, 8, 5, ST[2], ST[3], ST[0], ST[4])
    c.ell(16, 7 + b, 5, 4, GR[1]); c.ell(15, 6 + b, 3, 2, GR[2])
    c.line(13, 4 + b, 11, 1 + b, CON[3]); c.line(19, 4 + b, 21, 1 + b, CON[3])
    c.rect(16, 9 + b, 5, 2, O); c.px(17, 9 + b, CON[3]); c.px(19, 9 + b, CON[3])
    ay = 12 + b + (2 if frame else 0)
    c.rect(18, ay, 4, 7, GR[1]); c.rect(18, ay, 1, 7, GR[2])
    c.rect(1, 12 + b, 3, 7, GR[0])
    c.outline()
    c.px(17, 6 + b, RED); c.px(20, 6 + b, RED); c.px(17, 5 + b, RED2)
    for x in (18, 20, 22):
        c.px(x, ay + 7, CON[3])
    return c

SPRITES['enemy_brute_0'] = lambda: brute(0)
SPRITES['enemy_brute_1'] = lambda: brute(1)

RIDER = [
    ["......y.y.y.....",
     "......yyyyy.....",
     "......yyRyy.....",
     ".....hssses.....",
     ".....hssssss....",
     "......SsssS.....",
     "....kkaaaaa.....",
     "...kkaaaaaaa....",
     "...kkaagaaAa....",
     "..kkkaagaaAs....",
     "..kkkaagaaAs....",
     ".kkkkaagaa......",
     ".kkkkLLLLLL.....",
     "kkkK..LLLLLLL...",
     "kkK.....LLbb....",
     "kK.............."],
]
RIDER.append(RIDER[0][:12] + [".kkkkLLLLLL.....", "kkkk..LLLLLLL...", ".kkK....LLbb....", "..kK............"])
RIDER_PAL = {'y': YE, 'R': RED, 'h': DI[1], 's': SK, 'S': SK2, 'e': O, 'k': CRIM, 'K': CRIM2, 'a': ST[2],
             'A': ST[1], 'g': YE, 'L': ST[0], 'b': DI[1]}

def player(frame, lean=False):
    """lean=True: moving forward, board nose dips, rider leans in, thrust streams backwards"""
    bob = frame
    tilt = (lambda x: round((x - 14) / 11 * 1.5)) if lean else (lambda x: 0)
    rider = C(28, 36)
    rider.grid(RIDER[frame], RIDER_PAL, 4, 6 + bob)
    board = C(28, 36)
    board.ell(14, 24 + bob, 11, 3, ST[2])
    board.rect(4, 22 + bob, 20, 1, ST[3]); board.rect(5, 26 + bob, 18, 1, ST[1])
    board.rect(7, 24 + bob, 14, 1, OR)
    board.rect(3, 23 + bob, 3, 3, ST[1])
    board.poly([(9, 27 + bob), (19, 27 + bob), (17, 30 + bob), (11, 30 + bob)], ST[1])
    c = C(28, 36)
    for y in range(36):
        shift = max(0, round((22 + bob - y) * .26)) if lean else 0
        for x in range(28):
            if rider.p[y][x]:
                c.px(x + shift, y + tilt(x + shift), rider.p[y][x])
    for y in range(36):
        for x in range(28):
            if board.p[y][x]:
                c.px(x, y + tilt(x), board.p[y][x])
    c.outline()
    c.px(25, 24 + bob + tilt(25), CY[3]); c.px(24, 24 + bob + tilt(24), CY[2])
    glow = 4 if frame == 0 else 2
    if lean:
        for i in range(glow + 1):  # exhaust angled back and down
            c.rect(11 - i * 2, 31 + bob + i, 5 - min(i, 3), 1, A(OR2 if i == 0 else OR, 230 - i * 45))
        c.px(12, 31 + bob, YE2); c.px(13, 31 + bob, YE2)
        for x0, y0, n in ((0, 12 + bob, 4), (1, 18 + bob, 3), (0, 24 + bob, 2)):  # speed lines
            c.rect(x0, y0, n, 1, A(CON[3], 110))
    else:
        for i in range(glow):
            c.rect(12 - (glow - i) // 2, 32 + bob + i, 4 + (glow - i), 1, A(OR2 if i == 0 else OR, 220 - i * 50))
        c.px(13, 32 + bob, YE2); c.px(14, 32 + bob, YE2)
    return c

SPRITES['player_0'] = lambda: player(0)
SPRITES['player_1'] = lambda: player(1)
SPRITES['player_lean_0'] = lambda: player(0, True)
SPRITES['player_lean_1'] = lambda: player(1, True)


# ---------------------------------------------------------------- ranged infected
ACID, ACID2 = H('#c6ff5a'), H('#f2ffc4')
SPIT_BODY = [
    "................",
    "................",
    "........gG......",
    ".......gggg.....",
    "....PPggggggg...",
    "...PpPgggRggg...",
    "...PPPgggggMMw..",
    "...PpPggggMM....",
    "....PPgggggg....",
    ".....ggggggg....",
    "......gDgggD....",
    ".....gg.gg..D...",
    ".....g..gg..w...",
    ".....w..ggg.....",
    "........ggg.....",
]
SPIT_LEGS = [
    [".......DgggD....", ".......D...D....", "......DD...DD...", "................", "................"],
    [".......DgggD....", "........DDD.....", ".......DD.DD....", "................", "................"],
]
SPIT_PAL = {'g': GR[1], 'G': GR[2], 'D': GR[0], 'P': PU[1], 'p': PU[2], 'R': RED, 'M': O, 'w': CON[3], 'a': ACID}

def spitter(frame):
    c = C(16, 20, seed=50 + frame)
    body = list(SPIT_BODY)
    legs = SPIT_LEGS[0 if frame == 2 else frame]
    pal = dict(SPIT_PAL)
    if frame == 2:  # attack: head thrust forward, sac glowing, mouth open
        body[5] = "...PpPggggRggg.."
        body[6] = "...PPPgggggMaa.."
        body[7] = "...PpPggggMMa..."
        pal['p'] = PU[3]
    c.grid(body + legs, pal)
    c.speckle(0, 0, 16, 20, GR[1], GR[2], .1)
    c.outline()
    c.px(9 if frame != 2 else 10, 5, RED2)
    if frame == 2:
        c.px(15, 6, A(ACID2, 200)); c.px(15, 5, A(ACID, 140))
    return c

for _f, _n in ((0, 'enemy_ranged_0'), (1, 'enemy_ranged_1'), (2, 'enemy_ranged_attack')):
    SPRITES[_n] = (lambda f=_f: spitter(f))

@sprite('acid_spit')
def _():
    c = C(10, 6)
    for i, a in enumerate((60, 110, 170)):
        c.px(i, 3, A(ACID, a))
    c.px(2, 2, A(ACID, 90))
    c.ell(6, 3, 2, 2, ACID); c.px(6, 2, ACID2); c.px(7, 3, ACID2); c.px(5, 4, GR[2])
    return c

@sprite('acid_splat')
def _():
    c = C(12, 6)
    c.ell(6, 5, 5, 1, GR[2], ymax=5); c.ell(6, 5, 3, 1, ACID, ymax=5)
    for x, y in ((1, 2), (3, 1), (6, 0), (9, 1), (11, 3), (8, 2)):
        c.px(x, y, ACID if (x + y) % 2 else ACID2)
    return c

# ---------------------------------------------------------------- terrain (32x32, tiles horizontally)
def ground(kind):
    c = C(32, 32, seed={'top': 31, 'alt': 32, 'fill': 33}[kind])
    r = c.r
    top = 0 if kind == 'fill' else 4
    c.rect(0, top, 32, 32 - top, DI[1] if kind != 'fill' else DI[0])
    base = c.get(0, 31)
    c.speckle(0, top, 32, 32, base, DI[0] if kind != 'fill' else DI[1], .16)
    c.speckle(0, top + 6, 32, 32, base, DI[2] if kind != 'fill' else H('#1d130d'), .06)
    for _ in range(4 if kind != 'fill' else 6):  # stones, wrapped so the tile stays seamless
        x, y, w = r.randint(0, 31), r.randint(top + 6, 29), r.randint(2, 3)
        for i in range(w):
            c.px((x + i) % 32, y, CON[1]); c.px((x + i) % 32, y - 1, CON[2] if i else CON[1])
    if kind != 'fill':
        for x in range(32):
            d = round(math.sin(2 * math.pi * x / 32 * 2) * .6 + math.sin(2 * math.pi * x / 32 * 5 + 1) * .5)
            y0 = top + d
            for y in range(y0, top):
                c.px(x, y, DI[2])
            c.px(x, y0, DI[3]); c.px(x, y0 + 1, DI[2]); c.px(x, y0 + 2, DI[2] if x % 3 else DI[1])
        for x in (3, 13, 22, 29):  # dry grass tufts
            g = c.get(x, top) and top - 1
            for dx, h in ((0, 2), (1, 3), (2, 1)):
                for y in range(h):
                    c.px((x + dx) % 32, top - 1 - y + (1 if dx == 2 else 0), H('#8a8a46') if y == h - 1 else H('#5f6a32'))
        if kind == 'alt':  # buried scrap
            c.rect(8, 9, 7, 2, RU[1]); c.rect(8, 9, 7, 1, RU[2]); c.px(10, 9, RU[3])
            c.rect(20, 14, 2, 6, ST[2]); c.rect(20, 14, 1, 6, ST[3]); c.px(20, 13, ST[3])
            c.px(26, 6, CY[2])
    return c

SPRITES['ground_top'] = lambda: ground('top')
SPRITES['ground_top_alt'] = lambda: ground('alt')
SPRITES['ground_fill'] = lambda: ground('fill')

# ---------------------------------------------------------------- background
def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)

BAYER = ((0, .5), (.75, .25))

def gradient(c, stops, levels=4):
    for y in range(c.h):
        for (y0, a), (y1, b) in zip(stops, stops[1:]):
            if y0 <= y <= y1:
                break
        f = (y - y0) / max(1, y1 - y0) * levels
        for x in range(c.w):
            lv = math.floor(f) + (1 if f - math.floor(f) > BAYER[y % 2][x % 2] else 0)
            c.px(x, y, lerp(H(a), H(b), min(lv, levels) / levels))

def sky(night):
    c = C(320, 180, seed=41)
    if night:
        gradient(c, [(0, '#070918'), (80, '#121633'), (140, '#2a2350'), (179, '#4a2d5c')])
        for _ in range(140):
            x, y = c.r.randint(0, 319), c.r.randint(0, 135)
            c.px(x, y, A(c.r.choice((CON[3], CY[3], YE2, (255, 255, 255, 255))), c.r.choice((90, 150, 230))))
        for x, y in ((40, 20), (150, 45), (205, 15), (300, 70)):
            c.px(x, y, (255, 255, 255, 255))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.px(x + dx, y + dy, A(CY[3], 130))
    else:
        gradient(c, [(0, '#3d5f94'), (70, '#6f98c6'), (130, '#b8c9d6'), (160, '#f0c58f'), (179, '#f6a96b')])
        for cx, cy, n in ((40, 40, 5), (170, 25, 7), (270, 60, 4), (120, 85, 3)):
            for i in range(n):
                c.ell(cx + i * 6, cy - (2 if i % 2 else 0), 5 - (i in (0, n - 1)) * 2, 3, A((255, 255, 255, 255), 170))
            c.rect(cx - 3, cy + 2, n * 6 + 2, 1, A(H('#9fb4cf'), 120))
    return c


# sun and moon are separate so the game can move them along an arc as a clock
@sprite('sun')
def _():
    c = C(48, 48)
    c.ell(24, 24, 22, 22, A(YE2, 40)); c.ell(24, 24, 14, 14, A(YE2, 70)); c.ell(24, 24, 9, 9, H('#fff4cf'))
    c.ell(22, 22, 4, 4, (255, 255, 255, 255))
    return c

@sprite('moon')
def _():
    c = C(34, 34)
    c.ell(17, 17, 16, 16, A(H('#ece6c8'), 25)); c.ell(17, 17, 13, 13, A(H('#ece6c8'), 35))
    c.ell(17, 17, 10, 10, H('#ece6c8')); c.ell(21, 19, 8, 8, H('#cfc8a8'))
    for x, y, rr in ((13, 13, 2), (19, 22, 1), (22, 14, 1)):
        c.ell(x, y, rr, rr, H('#b4ad8e'))
    return c

def arc_pos(t, w=320, horizon=150, height=120, size=48):
    """t = 0..1 through the day (or night): left horizon -> top -> right horizon"""
    return round(t * w - size / 2), round(horizon - math.sin(math.pi * t) * height - size / 2)

SPRITES['sky_day'] = lambda: sky(False)
SPRITES['sky_night'] = lambda: sky(True)

def heights(w, base, waves):
    return [base - sum(a * math.sin(2 * math.pi * k * x / w + ph) for a, k, ph in waves) for x in range(w)]

def mountains(night):
    c = C(320, 90)
    back, front, rim = ((H('#3a3560'), H('#2b2a4f'), H('#4a4475')) if night else
                        (H('#a7b4cf'), H('#7d8db0'), H('#b9c6dd')))
    for col, hs in ((back, heights(320, 40, [(10, 2, .9), (6, 5, 2.1), (3, 11, .4)])),
                    (front, heights(320, 55, [(12, 1, .3), (8, 3, 1.1), (4, 7, 2.0), (2, 13, 0)]))):
        for x, t in enumerate(hs):
            for y in range(round(t), 90):
                c.px(x, y, col)
            if col == front:
                c.px(x, round(t), rim)
    # the far-off weapon that shot the ship down (story hook), standing on a peak
    tx = 214
    ty = round(heights(320, 55, [(12, 1, .3), (8, 3, 1.1), (4, 7, 2.0), (2, 13, 0)])[tx])
    dark = H('#1d1c38') if night else H('#5f6d90')
    c.rect(tx - 2, ty - 26, 5, 26, dark); c.rect(tx - 4, ty - 6, 9, 6, dark)
    c.rect(tx - 3, ty - 30, 7, 5, dark); c.line(tx + 2, ty - 29, tx + 9, ty - 37, dark); c.line(tx + 2, ty - 28, tx + 9, ty - 36, dark)
    c.px(tx, ty - 31, RED)
    if night:
        c.ell(tx, ty - 31, 2, 2, A(RED, 60))
    return c

SPRITES['bg_mountains_day'] = lambda: mountains(False)
SPRITES['bg_mountains_night'] = lambda: mountains(True)

def ruins(night):
    c = C(320, 80, seed=77)
    r = c.r
    body, win, rim = ((H('#1c1d36'), H('#14152a'), H('#2a2b4a')) if night else
                      (H('#4f5a78'), H('#414a66'), H('#66729a')))
    x = 0
    while x < 316:
        w, h = r.randint(10, 26), r.randint(16, 52)
        broken = r.random() < .5
        for i in range(w):
            top = 72 - h + (r.randint(0, 5) if broken and i > w // 3 else 0)
            for y in range(top, 80):
                c.px((x + i) % 320, y, body)
            c.px((x + i) % 320, top, rim)
        for wy in range(72 - h + 5, 70, 6):
            for wx in range(x + 2, x + w - 2, 4):
                lit = night and r.random() < .05
                c.rect(wx % 320, wy, 2, 3, (YE if r.random() < .6 else OR) if lit else win)
        if r.random() < .3:
            c.line((x + w // 2) % 320, 72 - h, (x + w // 2) % 320, 72 - h - 8, body)
            if night:
                c.px((x + w // 2) % 320, 72 - h - 9, RED)
        x += w + r.randint(0, 8)
    hs = heights(320, 74, [(2, 3, .5), (1, 8, 1.2)])
    for x, t in enumerate(hs):
        for y in range(round(t), 80):
            c.px(x, y, rim if y == round(t) else body)
    return c

SPRITES['bg_ruins_day'] = lambda: ruins(False)
SPRITES['bg_ruins_night'] = lambda: ruins(True)

def scene(built, night):
    """320x180 mock-up showing how the layers stack (preview only)."""
    t = 'night' if night else 'day'
    sc = C(320, 180)
    def blit(s, ox, oy):
        for j in range(s.h):
            for i in range(s.w):
                if s.p[j][i]:
                    sc.px(ox + i, oy + j, s.p[j][i])
    blit(built['sky_' + t], 0, 0)
    body = built['moon' if night else 'sun']
    blit(body, *arc_pos(.7 if night else .3, size=body.w))
    blit(built['bg_mountains_' + t], 0, 70)
    blit(built['bg_ruins_' + t], 0, 80)
    for i, x in enumerate(range(0, 320, 32)):
        blit(built['ground_top_alt' if i % 3 == 1 else 'ground_top'], x, 148)
    for name, x in (('holo_wall', 40), ('npc_guard_0', 80), ('player_0', 120), ('npc_builder_1', 160),
                    ('enemy_ranged_attack', 230), ('enemy_0', 260), ('enemy_brute_0', 285)):
        s = built[name]
        blit(s, x, 152 - s.h + 1)
    blit(built['acid_spit'], 205, 140)
    if night:
        for y in range(180):
            for x in range(320):
                sc.px(x, y, A(H('#0a0c2a'), 70))
    return sc


FONT = {  # 3x5 pixel font for preview labels
    'A': "010101111101101", 'B': "110101110101110", 'C': "011100100100011", 'D': "110101101101110",
    'E': "111100110100111", 'F': "111100110100100", 'G': "011100101101011", 'H': "101101111101101",
    'I': "111010010010111", 'J': "001001001101010", 'K': "101101110101101", 'L': "100100100100111",
    'M': "101111111101101", 'N': "110101101101101", 'O': "010101101101010", 'P': "110101110100100",
    'Q': "010101101110011", 'R': "110101110101101", 'S': "011100010001110", 'T': "111010010010010",
    'U': "101101101101111", 'V': "101101101101010", 'W': "101101111111101", 'X': "101101010101101",
    'Y': "101101010010010", 'Z': "111001010100111", '0': "111101101101111", '1': "010110010010111",
    '2': "110001010100111", '3': "110001010001110", '4': "101101111001001", '5': "111100110001110",
    '6': "011100110101010", '7': "111001010010010", '8': "010101010101010", '9': "010101011001110",
    '_': "000000000000111", '-': "000000111000000", '&': "010101010101011", ' ': "000000000000000",
}

def text(c, x, y, msg, col, sc=2):
    for ch in msg.upper():
        g = FONT.get(ch, FONT[' '])
        for i, bit in enumerate(g):
            if bit == '1':
                c.rect(x + (i % 3) * sc, y + (i // 3) * sc, sc, sc, col)
        x += 4 * sc

SECTIONS = [
    ('Characters', ('player_', 'npc_')),
    ('Enemies', ('enemy_', 'acid_')),
    ('Coins', ('coin', 'coin_spin_')),
    ('Buildings & defences', ('cannon_', 'turret', 'turret_', 'dirt_mound', 'wall_', 'holo_wall', 'coin_factory',
                              'dome', 'dome_', 'tool_stand', 'weapon_stand', 'merchant_drone')),
    ('Props', ('scrap_pile', 'broken_building', 'crashed_ship', 'rift_portal')),
    ('Terrain', ('ground_',)),
    ('Background', ('sun', 'moon', 'sky_', 'bg_')),
]

def preview(sprites, path, scale=3, maxw=2000, pad=14):
    def match(name, keys):
        return any(name == k or (k.endswith('_') and name.startswith(k)) for k in keys)
    groups = [(t, [(n, s) for n, s in sprites.items() if match(n, keys)]) for t, keys in SECTIONS]
    seen = {n for _, g in groups for n, _ in g}
    groups.append(('Other', [(n, s) for n, s in sprites.items() if n not in seen]))
    # layout pass
    layout, y = [], pad
    for title, items in groups:
        if not items:
            continue
        layout.append(('title', title, pad, y)); y += 15 + pad // 2
        x, rowh = pad, 0
        for n, s in items:
            cw = max(s.w * scale, len(n) * 8)
            if x + cw > maxw - pad and x > pad:
                y += rowh + pad; x, rowh = pad, 0
            layout.append(('sprite', (n, s), x, y))
            rowh = max(rowh, s.h * scale + 14)
            x += cw + pad
        y += rowh + pad * 2
    out = C(maxw, y)
    out.rect(0, 0, maxw, y, H('#3a3550'))
    rowbottom = {}
    for kind, item, x, yy in layout:  # bottom-align sprites in each row
        if kind == 'sprite':
            rowbottom[yy] = max(rowbottom.get(yy, 0), item[1].h * scale)
    for kind, item, x, yy in layout:
        if kind == 'title':
            text(out, x, yy, item, YE, 3)
            continue
        n, s = item
        oy = yy + rowbottom[yy] - s.h * scale
        out.rect(x - 1, oy - 1, s.w * scale + 2, s.h * scale + 2, H('#332f47'))
        for j in range(s.h):
            for i in range(s.w):
                if s.p[j][i]:
                    out.rect(x + i * scale, oy + j * scale, scale, scale, s.p[j][i])
        text(out, x, yy + rowbottom[yy] + 4, n, H('#d8d4e8'))
    out.save(path)


if __name__ == '__main__':
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    built = {}
    for name, fn in SPRITES.items():
        s = fn()
        s.save(os.path.join(outdir, name + '.png'))
        built[name] = s
    preview(built, os.path.join(outdir, '_preview.png'))
    for night in (False, True):
        sc = scene(built, night)
        sc.save(os.path.join(outdir, '_scene_%s.png' % ('night' if night else 'day')), scale=3)
    print(len(built), 'sprites ->', outdir)
