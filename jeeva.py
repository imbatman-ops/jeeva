#!/usr/bin/env python3
"""
JEEVA // ASCII AK-47 firefight  -  pure Python, 24-bit ANSI, no dependencies.
An AK fires tracer rounds that arc across the screen, explode into neon sparks
and gradually assemble the word JEEVA, which then burns with fire and neon.

Run:   python jeeva.py            (ESC, Q or CTRL+C to quit)
Dev:   python jeeva.py --bench 600 [--size 120x40]   headless timing
       python jeeva.py --dump 900 [--size 120x40]    print a plain-text frame
"""
import sys, os, time, math, random, shutil

IS_WIN = os.name == "nt"
TAU = math.tau
SIN = [math.sin(i * TAU / 256) for i in range(256)]


# ------------------------------------------------------------------ colours
def rgb(r, g, b):
    r = 0 if r < 0 else 255 if r > 255 else int(r)
    g = 0 if g < 0 else 255 if g > 255 else int(g)
    b = 0 if b < 0 else 255 if b > 255 else int(b)
    return (r << 16) | (g << 8) | b


def mix(c1, c2, u):
    return (c1[0] + (c2[0] - c1[0]) * u, c1[1] + (c2[1] - c1[1]) * u,
            c1[2] + (c2[2] - c1[2]) * u)


def gradient(stops, n):
    out = []
    for i in range(n):
        t = i / (n - 1)
        for j in range(len(stops) - 1):
            p0, c0 = stops[j]
            p1, c1 = stops[j + 1]
            if t <= p1 or j == len(stops) - 2:
                u = 0 if p1 == p0 else min(1, max(0, (t - p0) / (p1 - p0)))
                out.append(rgb(*mix(c0, c1, u)))
                break
    return out


FIRE = gradient([(0, (255, 255, 240)), (.18, (255, 230, 110)), (.4, (255, 140, 30)),
                 (.7, (210, 45, 10)), (1, (30, 5, 5))], 32)
NEON_KEYS = [(0, 240, 255), (70, 110, 255), (170, 70, 255), (255, 50, 200),
             (255, 70, 110), (255, 150, 30), (255, 225, 60), (80, 255, 150)]


def boom_lut(c):
    w = (255, 255, 255)
    return gradient([(0, w), (.12, mix(c, w, .6)), (.35, c),
                     (.7, mix(c, (0, 0, 0), .65)), (1, (8, 4, 12))], 24)


BOOM = [boom_lut(c) for c in NEON_KEYS]
HOT = gradient([(0, (255, 120, 40)), (.5, (255, 230, 120)), (1, (255, 255, 255))], 16)
NEON, NEONBG = [], []
for _h in range(64):
    _p = _h / 64 * len(NEON_KEYS)
    _i = int(_p)
    _c = mix(NEON_KEYS[_i], NEON_KEYS[(_i + 1) % len(NEON_KEYS)], _p - _i)
    _row = []
    for _b in range(16):
        _k = .22 + .78 * _b / 15
        _col = mix((0, 0, 0), _c, _k)
        _col = mix(_col, (255, 255, 255), max(0, (_b - 11) / 4) * .4)
        _row.append(rgb(*_col))
    NEON.append(_row)
    NEONBG.append([rgb(*mix((0, 0, 0), _c, .05 + .16 * l / 7)) for l in range(8)])
RAMP = ".:-+*#%@"


def dir_char(vx, vy):
    a = math.atan2(2 * vy, vx) % math.pi
    if a < .39 or a > 2.75:
        return "-"
    if a < 1.18:
        return "\\"
    if a < 1.96:
        return "|"
    return "/"


# ------------------------------------------------------------------ rifle art
RW, RH = 124, 42           # design grid in square pixels
PARTS = [
    ("wood", [(2, 9), (30, 8), (30, 20), (14, 24), (4, 27), (1, 22)]),
    ("dark", [(0, 10), (3, 9), (5, 27), (2, 26), (0, 22)]),
    ("steel", [(30, 8), (64, 8), (64, 21), (30, 21)]),
    ("steel2", [(31, 6), (62, 6), (64, 8), (31, 8)]),
    ("dark", [(44, 10), (56, 10), (56, 13), (44, 13)]),
    ("steel2", [(52, 13), (57, 13), (57, 16), (52, 16)]),
    ("steel", [(64, 5), (98, 5), (98, 9), (64, 9)]),
    ("wood", [(64, 9), (92, 9), (95, 13), (64, 13)]),
    ("wood", [(64, 13), (92, 13), (92, 22), (64, 23)]),
    ("dark", [(62, 2), (72, 2), (74, 7), (62, 7)]),
    ("steel2", [(96, 6), (104, 6), (104, 17), (96, 17)]),
    ("steel", [(92, 12), (122, 12), (122, 16), (92, 16)]),
    ("steel2", [(106, 1), (109, 1), (109, 12), (106, 12)]),
    ("steel", [(102, 9), (112, 9), (112, 12), (102, 12)]),
    ("dark", [(115, 10), (124, 9), (124, 18), (115, 17.5)]),
    ("grip", [(42, 21), (51, 21), (47, 37), (38, 37)]),
    ("steel", [(52, 21), (54, 21), (54, 28), (52, 28)]),
    ("steel", [(52, 26), (64, 26), (64, 28), (52, 28)]),
    ("steel", [(62, 21), (64, 21), (64, 28), (62, 28)]),
    ("dark", [(57, 21), (59, 21), (58, 26), (56, 26)]),
    ("mag", [(66, 21), (78, 21), (82, 27), (88, 34), (94, 40), (82, 41),
             (76, 36), (70, 30), (66, 25)]),
]
MAT = {"wood": (176, 100, 48), "steel": (150, 160, 178), "steel2": (200, 210, 228),
       "dark": (70, 74, 90), "grip": (92, 52, 36), "mag": (110, 84, 66)}
FULL = {"wood": "%", "steel": "#", "steel2": "@", "dark": "#", "grip": "%", "mag": "8"}


def _pip(x, y, poly):
    ins = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            ins = not ins
        j = i
    return ins


_GRID = None


def rifle_grid():
    global _GRID
    if _GRID is None:
        g = [[0] * RW for _ in range(RH)]
        for pid, (_, poly) in enumerate(PARTS, 1):
            x0 = max(0, int(min(p[0] for p in poly)))
            x1 = min(RW - 1, int(max(p[0] for p in poly)))
            y0 = max(0, int(min(p[1] for p in poly)))
            y1 = min(RH - 1, int(max(p[1] for p in poly)))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if _pip(x + .5, y + .5, poly):
                        g[y][x] = pid
        _GRID = g
    return _GRID


def rasterize_rifle(wr):
    """-> (cells, rows). cell = (cx, cy, char, rgb tuple, packed, is_metal)"""
    g = rifle_grid()
    ppc = RW / wr
    ppr = 2 * ppc
    rows = int(math.ceil(RH / ppr))
    occ = {}
    for cy in range(rows):
        for cx in range(wr):
            cnt = {}
            tot = 0
            for sj in range(4):
                py = int((cy + (sj + .5) / 4) * ppr)
                if py >= RH:
                    continue
                for si in range(3):
                    px = int((cx + (si + .5) / 3) * ppc)
                    if px >= RW:
                        continue
                    pid = g[py][px]
                    if pid:
                        cnt[pid] = cnt.get(pid, 0) + 1
                        tot += 1
            if tot:
                pid = max(cnt, key=lambda k: (cnt[k], k))
                occ[(cx, cy)] = (PARTS[pid - 1][0], tot / 12.0)
    cells = []
    for (cx, cy), (mat, cov) in occ.items():
        if cov < .3:
            c = "."
        elif cov < .55:
            c = ":"
        elif cov < .8:
            c = "+"
        else:
            c = FULL[mat]
            if mat == "wood":
                c = "=" if cy % 2 == 0 else "%"
        shade = 1.2 - .6 * (cy + .5) / rows
        if (cx, cy - 1) not in occ:
            shade *= 1.25
        shade *= .94 + .12 * (((cx * 7919 + cy * 104729) % 97) / 97.0)
        shade *= .6 + .4 * cov
        base = MAT[mat]
        col = (min(255, base[0] * shade), min(255, base[1] * shade), min(255, base[2] * shade))
        cells.append((cx, cy, c, col, rgb(*col), mat in ("steel", "steel2")))
    return cells, rows


# ------------------------------------------------------------------ terminal io
class Term:
    def __init__(self):
        self.old = None
        if IS_WIN:
            try:
                import ctypes
                k = ctypes.windll.kernel32
                h = k.GetStdHandle(-11)
                m = ctypes.c_uint32()
                if k.GetConsoleMode(h, ctypes.byref(m)):
                    k.SetConsoleMode(h, m.value | 0x0004 | 0x0001)
            except Exception:
                pass
            os.system("")
            import msvcrt
            self.ms = msvcrt
        elif sys.stdin.isatty():
            import termios, tty
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        self.out = sys.stdout.buffer if hasattr(sys.stdout, "buffer") else None
        self.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[0m\x1b[2J")

    def write(self, s):
        data = s.encode("ascii", "replace")
        if self.out:
            self.out.write(data)
            self.out.flush()
        else:
            sys.stdout.write(s)
            sys.stdout.flush()

    def quit_pressed(self):
        try:
            if IS_WIN:
                q = False
                while self.ms.kbhit():
                    c = self.ms.getwch()
                    if c in ("\x00", "\xe0"):
                        self.ms.getwch()
                    elif c in ("\x1b", "\x03", "q", "Q"):
                        q = True
                return q
            if self.old is None:
                return False
            import select
            q = False
            while select.select([sys.stdin], [], [], 0)[0]:
                d = os.read(self.fd, 64)
                if not d:
                    break
                if d == b"\x1b" or d[:1] in (b"q", b"Q") or d == b"\x03":
                    q = True
            return q
        except Exception:
            return False

    def size(self):
        s = shutil.get_terminal_size((100, 30))
        return s.columns, s.lines

    def close(self):
        self.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        if self.old is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)


# ------------------------------------------------------------------ scene
FONT = {
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
}
WORD = "JEEVA"


class P:
    __slots__ = ("x", "y", "vx", "vy", "life", "mx", "lut", "drag", "grav", "kind")

    def __init__(s, x, y, vx, vy, life, lut, drag=1.0, grav=0.0, kind=0):
        s.x = x; s.y = y; s.vx = vx; s.vy = vy; s.life = life; s.mx = life
        s.lut = lut; s.drag = drag; s.grav = grav; s.kind = kind


class Bullet:
    __slots__ = ("pts", "t", "dur", "tgt", "lut", "tl", "acc", "n", "x", "y")


class Scene:
    PHASES = {"intro": 1.3, "form": 40, "hold": 7.0, "burn": 3.6, "rest": 0.9}

    def __init__(self, W, H):
        self.W, self.H, self.N = W, H, W * H
        self.t = 0.0
        self.quality = 1.0
        self.fps = 60.0
        self.layout()
        self.build_base()
        self.rcells, _ = rasterize_rifle(self.Wr)
        self.build_letters()
        N = self.N
        self.pch = ["\0"] * N; self.pfg = [-1] * N; self.pbg = [-1] * N
        self.prev_dirty = set(range(N))
        self.dirty = []
        self.parts, self.smoke, self.bullets, self.homing = [], [], [], []
        self.blasts, self.rings, self.lights = [], [], []
        self.flash = 0.0; self.recoil = 0.0
        self.phase = "intro"; self.phase_t = 0.0
        self.fire_timer = 0.0; self.burst_left = 0
        self.burst_rng = (5, 10); self.pause_rng = (.2, .5)
        self.flame_acc = 0.0; self.amb_acc = 0.0; self.glint = -1.0
        self.wave_x = -99.0; self.burn_x = -99.0
        self.reset_word()

    # ---- layout
    def layout(self):
        W, H = self.W, self.H
        U = H - 2
        best = None
        for sx in range(1, 10):
            for sy in range(1, 6):
                r = sx / sy
                if r < 1.2 or r > 3.2 or 29 * sx > W - 2 or 7 * sy > U - 10:
                    continue
                if best is None or sx * sy > best[0]:
                    best = (sx * sy, sx, sy)
        self.sx, self.sy = (1, 1) if best is None else (best[1], best[2])
        self.Lw, self.Lh = 29 * self.sx, 7 * self.sy
        rhmax = max(6, U - self.Lh - 3)
        wr = int(max(30, min(100, W * .68, rhmax / .1694)))
        while math.ceil(RH / (2 * RW / wr)) > rhmax and wr > 24:
            wr -= 2
        self.Wr = wr
        self.ppc = RW / wr
        self.ppr = 2 * self.ppc
        rows = int(math.ceil(RH / self.ppr))
        free = max(0, U - (rows + 2 + self.Lh))
        self.rx0, self.ry0 = 2, 1 + free // 3
        self.lx0 = (W - self.Lw) // 2
        self.ly0 = self.ry0 + rows + 2 + free // 3
        self.floor_y = self.ly0 + self.Lh
        self.refl = max(0, min(self.Lh, H - 1 - self.floor_y))
        self.mx = self.rx0 + wr + .5
        self.my = self.ry0 + 14.5 / self.ppr
        self.ex = self.rx0 + 50 / self.ppc
        self.ey = self.ry0 + 11.5 / self.ppr

    def build_base(self):
        W, H = self.W, self.H
        bg = [0] * self.N
        for y in range(H):
            ty = y / (H - 1)
            top = mix((4, 5, 16), (20, 8, 32), min(1, ty * 1.6))
            for x in range(W):
                dx = (x - W / 2) / (W / 2)
                dy = (y - H / 2) / (H / 2)
                v = max(.12, 1 - .55 * (dx * dx + dy * dy))
                c = top
                if y >= self.floor_y:
                    c = mix(top, (6, 18, 30), min(1, (y - self.floor_y) / 6.0))
                bg[y * W + x] = rgb(c[0] * v, c[1] * v, c[2] * v)
        for x in range(W):
            bg[x] = 0; bg[(H - 1) * W + x] = 0
        self.base_bg = bg
        self.base_ch = [" "] * self.N
        self.base_fg = [0] * self.N
        title = "A K - 4 7   //   J E E V A"
        for k, c in enumerate(title):
            i = (W - len(title)) // 2 + k
            self.base_ch[i] = c; self.base_fg[i] = rgb(70, 110, 130)
        msg = " ESC / CTRL+C to quit"
        for k, c in enumerate(msg):
            i = (H - 1) * W + k
            self.base_ch[i] = c; self.base_fg[i] = rgb(80, 80, 95)
        self.stars = []
        for _ in range(max(10, W * H // 110)):
            x = random.randrange(W); y = random.randrange(1, max(2, self.floor_y))
            self.stars.append((y * W + x, random.randrange(256), random.uniform(.5, 2)))

    def build_letters(self):
        pos = {}
        lcx, lcy, lk, lpx = [], [], [], []
        for k, letter in enumerate(WORD):
            for gy, row in enumerate(FONT[letter]):
                for gx, b in enumerate(row):
                    if b != "1":
                        continue
                    for dy in range(self.sy):
                        for dx in range(self.sx):
                            cx = self.lx0 + (k * 6 + gx) * self.sx + dx
                            cy = self.ly0 + gy * self.sy + dy
                            pos[(cx, cy)] = len(lcx)
                            lcx.append(cx); lcy.append(cy); lk.append(k)
        n = len(lcx)
        self.n, self.lcx, self.lcy, self.lk = n, lcx, lcy, lk
        self.edge = [any((cx + a, cy + b) not in pos for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                     for cx, cy in zip(lcx, lcy)]
        self.top = [i for i in range(n) if (lcx[i], lcy[i] - 1) not in pos]
        self.hbase = [int((lcx[i] - self.lx0) / self.Lw * 40 + (lcy[i] - self.ly0) * 1.2) for i in range(n)]
        self.ph = [random.randrange(256) for _ in range(n)]
        self.dec = [random.uniform(1.0, 2.6) for _ in range(n)]
        rx, ry = 2 * self.sx, 2 * self.sy
        self.nb = []
        for i in range(n):
            c = []
            for dy in range(-ry, ry + 1):
                for dx in range(-rx, rx + 1):
                    j = pos.get((lcx[i] + dx, lcy[i] + dy))
                    if j is not None and j != i:
                        c.append((dx * dx + 4 * dy * dy, j))
            c.sort()
            self.nb.append([j for _, j in c[:16]])
        self.fill_k = max(4, n // 90)

    def reset_word(self):
        n = self.n
        self.want = [False] * n; self.fill = [0.0] * n; self.hot = [0.0] * n
        self.unfilled = set(range(n)); self.want_count = 0

    # ---- helpers
    def set_want(self, j, heat=.9):
        if not self.want[j]:
            self.want[j] = True
            self.unfilled.discard(j)
            self.want_count += 1
        if self.hot[j] < heat:
            self.hot[j] = heat

    def add(self, p):
        if len(self.parts) < 1800:
            self.parts.append(p)

    def light(self, x, y, rx, ry, col, k, life):
        self.lights.append([x, y, rx, ry, col, k, life, life])

    def glow(self, x, y, rx, ry, col, k, smoke=0):
        W, H = self.W, self.H
        x0 = max(0, int(x - rx)); x1 = min(W - 1, int(x + rx))
        y0 = max(1, int(y - ry)); y1 = min(H - 2, int(y + ry))
        bg = self.bg; dirty = self.dirty
        irx = 1.0 / (rx * rx); iry = 1.0 / (ry * ry)
        r, g, b = col
        for yy in range(y0, y1 + 1):
            dy = (yy - y) * (yy - y) * iry
            base = yy * W
            for xx in range(x0, x1 + 1):
                d = (xx - x) * (xx - x) * irx + dy
                if d < 1.0:
                    f = (1.0 - d)
                    f = f * f * k
                    i = base + xx
                    c = bg[i]
                    nr = (c >> 16) + int(r * f); ng = ((c >> 8) & 255) + int(g * f); nb = (c & 255) + int(b * f)
                    bg[i] = ((255 if nr > 255 else nr) << 16) | ((255 if ng > 255 else ng) << 8) | (255 if nb > 255 else nb)
                    dirty.append(i)
                    if smoke and f > .12 and self.ch[i] == " " and (xx * 31 + yy * 17 + smoke) % 4 == 0:
                        self.ch[i] = ".:'"[(xx + yy + smoke) % 3]
                        v = int(60 + 120 * f)
                        self.fg[i] = rgb(v, v, v + 10)

    # ---- shooting
    def shoot(self):
        self.flash = 1.0
        self.recoil = min(1.4, self.recoil + .7)
        q = self.quality
        for _ in range(int(7 * q) + 1):
            a = random.gauss(0, .7)
            sp = random.uniform(20, 55)
            self.add(P(self.mx, self.my, math.cos(a) * sp, math.sin(a) * sp * .5,
                       random.uniform(.12, .3), FIRE, 1.5, 0, 0))
        for _ in range(3):
            self.smoke.append([self.mx, self.my, random.uniform(5, 16), random.uniform(-4, 1),
                               1.0, 0.0, random.uniform(1.4, 2.4), .9])
        self.add(P(self.ex, self.ey, random.uniform(-6, 3), -random.uniform(11, 19), 1.0,
                   [rgb(240, 190, 70)] * 4, 0.2, 48, 4))
        if self.phase == "form" and self.unfilled and random.random() > .12:
            tgt = random.choice(tuple(self.unfilled))
        elif self.phase in ("hold", "burn", "form") and random.random() > .12:
            tgt = random.randrange(self.n)
        else:
            tgt = -1
        if tgt >= 0:
            tx, ty = self.lcx[tgt] + .5, self.lcy[tgt] + .5
        else:
            tx, ty = self.W - 3, self.my + random.uniform(-3, 9)
        b = Bullet()
        mx, my = self.mx, self.my
        d = max(12, .35 * abs(tx - mx) + 8)
        p1 = (mx + d, my - random.uniform(0, 2))
        p2 = (tx + random.uniform(-4, 4), max(1, ty - min(14, (ty - my) * .7 + 4)))
        b.pts = ((mx, my), p1, p2, (tx, ty))
        length = abs(tx - mx) + abs(ty - my) + d
        b.dur = max(.3, length / random.uniform(150, 210))
        b.t = 0.0; b.tgt = tgt; b.lut = random.choice(BOOM); b.tl = .2; b.acc = 0.0
        b.n = max(8, int(length * .2 * 1.5)); b.x = mx; b.y = my
        self.bullets.append(b)

    @staticmethod
    def bez(p, t):
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        return (a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0],
                a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1])

    def explode(self, x, y, lut, power):
        q = self.quality
        n = int((20 + random.randint(0, 10)) * power * q)
        lut2 = random.choice(BOOM)
        for _ in range(n):
            a = random.uniform(0, TAU)
            sp = random.uniform(6, 46) * power ** .5
            self.add(P(x, y, math.cos(a) * sp, math.sin(a) * sp * .5, random.uniform(.35, 1.2),
                       lut if random.random() < .6 else lut2, 1.2, 24, 0))
        self.blasts.append([x, y, 0.0, .34, random.uniform(2.5, 4.2) * power, lut])
        self.rings.append([x, y, 0.0, .45, random.uniform(6, 10) * power, lut])
        self.light(x, y, 13 * power, 6.5 * power, (255, 200, 160), 1.2, .35)

    def impact(self, b):
        x, y = b.pts[3]
        self.explode(x, y, b.lut, 1.0 if b.tgt >= 0 else .7)
        i = b.tgt
        if i < 0:
            return
        self.hot[i] = 1.0
        for j in self.nb[i][:8]:
            self.hot[j] = max(self.hot[j], .8)
        if self.phase == "form":
            c = 0
            for j in self.nb[i]:
                if c >= self.fill_k:
                    break
                if not self.want[j]:
                    self.set_want(j); c += 1
            self.set_want(i)
            for k in range(5):
                if not self.unfilled:
                    break
                px, py = self.bez(b.pts, 1 - k * .015)
                tj = random.choice(tuple(self.unfilled))
                self.unfilled.discard(tj)
                a = random.uniform(0, TAU)
                sp = random.uniform(15, 40)
                self.homing.append([px, py, math.cos(a) * sp, math.sin(a) * sp * .5,
                                    self.lcx[tj] + .5, self.lcy[tj] + .5, tj, 0.0, b.lut])

    # ---- phase machine
    def start_phase(self, ph):
        self.phase, self.phase_t = ph, 0.0
        if ph == "form":
            self.reset_word(); self.burst_rng = (5, 10); self.pause_rng = (.2, .5)
        elif ph == "hold":
            self.wave_x = self.lx0 - 3; self.burst_rng = (3, 6); self.pause_rng = (.7, 1.4)
            for j in range(self.n):
                self.set_want(j, 0.0)
        elif ph == "burn":
            self.burn_x = self.lx0 - 3; self.burst_rng = (6, 12); self.pause_rng = (.25, .5)

    def update(self, dt):
        self.t += dt; self.phase_t += dt
        self.flash = max(0.0, self.flash - dt / .09)
        self.recoil *= math.exp(-dt * 14)
        ph = self.phase
        if ph == "intro" and self.phase_t > self.PHASES["intro"]:
            self.start_phase("form")
        elif ph == "form" and (self.want_count >= .97 * self.n or self.phase_t > 40):
            self.start_phase("hold")
        elif ph == "hold" and self.phase_t > self.PHASES["hold"]:
            self.start_phase("burn")
        elif ph == "burn" and self.phase_t > self.PHASES["burn"]:
            self.start_phase("rest")
        elif ph == "rest" and self.phase_t > self.PHASES["rest"]:
            self.start_phase("form")
        ph = self.phase
        if ph == "hold" and self.wave_x < self.lx0 + self.Lw + 4:
            self.wave_x += dt * self.Lw / 1.4
            for i in range(self.n):
                if abs(self.lcx[i] - self.wave_x) < 2 * self.sx:
                    self.hot[i] = 1.0
        if ph == "burn":
            self.burn_x += dt * (self.Lw + 8) / 2.2
            for i in range(self.n):
                if self.want[i] and self.lcx[i] < self.burn_x:
                    self.want[i] = False; self.hot[i] = 1.0
                    if random.random() < .35:
                        self.add(P(self.lcx[i], self.lcy[i], random.uniform(-8, 8), -random.uniform(4, 16),
                                   random.uniform(.5, 1.2), FIRE, .6, -4, 0))
        if ph == "hold" and random.random() < dt * 1.5:
            k = random.randrange(5)
            for i in range(self.n):
                if self.lk[i] == k:
                    self.hot[i] = max(self.hot[i], .55)
        if ph in ("form", "hold", "burn"):
            self.fire_timer -= dt
            guard = 0
            while self.fire_timer <= 0 and guard < 4:
                guard += 1
                if self.burst_left <= 0:
                    self.burst_left = random.randint(*self.burst_rng)
                self.shoot(); self.burst_left -= 1
                self.fire_timer += random.uniform(*self.pause_rng) if self.burst_left <= 0 \
                    else random.uniform(.085, .11)
        # flames + sparks rising from the word
        glow = (self.want_count / self.n) ** 2 if ph != "burn" else 1.0
        if ph == "burn":
            glow = 2.2
        rate = min(300, len(self.top) * 2.5) * glow * self.quality
        self.flame_acc += rate * dt
        while self.flame_acc >= 1 and self.top:
            self.flame_acc -= 1
            i = random.choice(self.top)
            if self.fill[i] < .7:
                continue
            lut = FIRE if random.random() < .7 else BOOM[(self.hbase[i] // 8) % 8]
            self.add(P(self.lcx[i] + random.uniform(-.4, .4), self.lcy[i] - .2, random.uniform(-1.5, 1.5),
                       -random.uniform(6, 13) * self.sy ** .5, random.uniform(.45, .9), lut, .3, 0, 3))
        # ambient smoke around the rifle
        self.amb_acc += dt
        if self.amb_acc > .35:
            self.amb_acc = 0
            self.smoke.append([self.mx - random.uniform(0, 25), self.my + random.uniform(-1, 4),
                               random.uniform(-1, 4), -random.uniform(.5, 2), 2.0, 0.0,
                               random.uniform(2.5, 4), .45])

    # ---- drawing
    def put(self, x, y, c, col):
        if 0 <= x < self.W and 1 <= y < self.H - 1:
            i = y * self.W + x
            self.ch[i] = c; self.fg[i] = col; self.dirty.append(i)

    def draw(self, dt):
        W, H = self.W, self.H
        self.ch = ch = self.base_ch[:]; self.fg = fg = self.base_fg[:]
        self.bg = bg = self.base_bg[:]
        dirty = self.dirty = []
        t = self.t
        tw = int(t * 40)
        for i, ph, sp in self.stars:
            v = .35 + .65 * (.5 + .5 * SIN[(ph + int(tw * sp)) & 255])
            ch[i] = "." if v < .8 else "+"
            fg[i] = rgb(80 * v, 100 * v, 150 * v); dirty.append(i)
        # lights
        keep = []
        for L in self.lights:
            L[6] -= dt
            if L[6] > 0:
                f = L[6] / L[7]
                self.glow(L[0], L[1], L[2], L[3], L[4], L[5] * f * f, 0)
                keep.append(L)
        self.lights = keep
        # rifle
        e = min(1.0, self.phase_t / 1.0) if self.phase == "intro" else 1.0
        slide = -int((self.Wr + 6) * (1 - e) ** 3)
        ox = self.rx0 + slide - int(self.recoil * 2.5 + .5)
        oy = self.ry0
        if self.phase in ("form", "hold") and self.glint < 0 and random.random() < dt / 4:
            self.glint = 0.0
        gp = -99
        if self.glint >= 0:
            self.glint += dt / 1.3
            gp = -10 + self.glint * (self.Wr + 20)
            if self.glint > 1:
                self.glint = -1.0
        fl = self.flash
        for cx, cy, c, rgbc, pk, metal in self.rcells:
            x = ox + cx
            if x < 0 or x >= W:
                continue
            i = (oy + cy) * W + x
            if fl > .02 or (metal and gp > -90):
                g = 0.0
                if fl > .02:
                    d = (self.Wr - cx) / self.Wr
                    g = fl * max(0, 1 - d * 1.2) ** 2 * 1.3
                a = 0.0
                if metal and gp > -90:
                    q = (cx + cy * .8 - gp) / 3.0
                    a = math.exp(-q * q) * .8
                col = rgb(rgbc[0] * (1 + g) + 160 * g + 200 * a, rgbc[1] * (1 + g) + 100 * g + 200 * a,
                          rgbc[2] * (1 + g) + 40 * g + 210 * a)
            else:
                col = pk
            ch[i] = c; fg[i] = col; dirty.append(i)
        # word
        self.draw_letters(dt, tw)
        # smoke
        ks = []
        for s in self.smoke:
            s[5] += dt
            if s[5] >= s[6]:
                continue
            s[0] += s[2] * dt; s[1] += s[3] * dt
            s[2] += random.uniform(-3, 3) * dt; s[3] -= .8 * dt
            s[4] += 2.4 * dt
            a = s[7] * (1 - s[5] / s[6]) ** 1.2
            if a > .03 and self.quality > .35:
                self.glow(s[0], s[1], s[4], s[4] * .55, (150, 155, 175), a * .4, int(t * 6) + 1)
            ks.append(s)
        self.smoke = ks
        self.run_particles(dt)
        self.run_blasts(dt)
        self.run_bullets(dt)
        self.run_homing(dt)
        if fl > .02:
            self.draw_flash(fl)
        txt = "%3d FPS" % self.fps
        for k, c in enumerate(txt):
            i = (H - 1) * W + W - len(txt) - 1 + k
            ch[i] = c; fg[i] = rgb(80, 80, 95); dirty.append(i)

    def draw_flash(self, fl):
        mx, my = self.mx - int(self.recoil * 2.5 + .5), self.my
        self.glow(mx + 3, my, 16 * fl + 2, 8 * fl + 1, (255, 150, 50), .9 * fl)
        for _ in range(random.randint(5, 8)):
            a = random.gauss(0, .5) if random.random() < .7 else random.choice((-1, 1)) * random.uniform(1, 1.7)
            ln = random.uniform(5, 13) * fl
            s = 0.0
            while s < ln:
                f = s / ln
                self.put(int(mx + math.cos(a) * s), int(my + math.sin(a) * s * .5),
                         "*" if f < .25 else ("=" if f < .6 and abs(a) < .3 else ("-" if f < .8 else ".")),
                         FIRE[int(f * 20)])
                s += .6
        for dx in range(0, 3):
            for dy in (-1, 0, 1):
                if random.random() < .85 - abs(dy) * .3:
                    self.put(int(mx + dx), int(my + dy * .6), random.choice("@#*"), FIRE[0])

    def draw_letters(self, dt, tw):
        W, ch, fg, bg, dirty = self.W, self.ch, self.fg, self.bg, self.dirty
        fill, want, hot, edge = self.fill, self.want, self.hot, self.edge
        lcx, lcy, ph, hb, dec = self.lcx, self.lcy, self.ph, self.hbase, self.dec
        tint = int(self.t * 10)
        ls = [0.0] * 5
        fy, refl = self.floor_y, (self.refl if self.quality > .6 else 0)
        H1 = self.H - 1
        for i in range(self.n):
            f = fill[i]
            if want[i]:
                if f < 1.0:
                    f = min(1.0, f + dt * 4.0); fill[i] = f
            elif f > 0.0:
                f = max(0.0, f - dt * dec[i]); fill[i] = f
            h = hot[i]
            if h > 0.0:
                h = max(0.0, h - dt * 1.8); hot[i] = h
            if f <= .02:
                continue
            ls[self.lk[i]] += f
            v = .6 + .18 * SIN[(ph[i] + tw) & 255]
            if edge[i]:
                v += .2
            v = v * (.3 + .7 * f) + h * .55
            bi = int(v * 15)
            bi = 15 if bi > 15 else 0 if bi < 0 else bi
            hi = (hb[i] + tint) & 63
            col = HOT[min(15, int(h * 15))] if h > .25 else NEON[hi][bi]
            ri = min(7, max(0, int(v * 8)))
            if f < .85:
                ri = min(ri, int(f * 8))
            k = lcy[i] * W + lcx[i]
            ch[k] = RAMP[ri]; fg[k] = col
            bg[k] = NEONBG[hi][min(7, int((f * .7 + h * .6) * 7))]
            dirty.append(k)
            if refl and f > .5:
                r = fy + (fy - 1 - lcy[i])
                if fy <= r < H1 and r - fy < refl:
                    k = r * W + lcx[i]
                    ch[k] = ":"; fg[k] = NEON[hi][3]; dirty.append(k)
        for kk in range(5):
            a = ls[kk] / max(1, self.n // 5)
            if a > .05:
                cxm = self.lx0 + (kk * 6 + 2.5) * self.sx
                c = NEON_KEYS[(kk * 2 + tint // 8) % 8]
                self.glow(cxm, self.ly0 + self.Lh / 2, 3.2 * self.sx + 4, self.Lh * .8 + 2,
                          c, .35 * a)

    def run_particles(self, dt):
        W, H = self.W, self.H
        ch, fg, dirty = self.ch, self.fg, self.dirty
        keep = []
        for p in self.parts:
            p.life -= dt
            if p.life <= 0:
                continue
            frac = p.life / p.mx
            k = p.kind
            lut = p.lut
            col = lut[int((1 - frac) * (len(lut) - 1))]
            if k == 0 or k == 4 or k == 3:
                d = 1.0 - p.drag * dt
                if d < 0:
                    d = 0.0
                if k == 3:
                    p.vx += random.uniform(-6, 6) * dt
                p.vy += p.grav * dt
                p.vx *= d; p.vy *= d if k != 3 else 1.0
                p.x += p.vx * dt; p.y += p.vy * dt
            if p.x < -3 or p.x > W + 3 or p.y > H + 2:
                continue
            if k == 0:
                if p.vx * p.vx + 4 * p.vy * p.vy > 140:
                    c = dir_char(p.vx, p.vy)
                else:
                    c = "*" if frac > .5 else "+" if frac > .25 else "."
                if random.random() < .5 and frac > .3:
                    self.add(P(p.x, p.y, 0, 0, .25, lut, 1, 0, 1))
            elif k == 1:
                c = ":" if frac > .5 else "."
            elif k == 3:
                c = "@" if frac > .75 else "%" if frac > .55 else "*" if frac > .38 else "+" if frac > .22 else ":" if frac > .1 else "."
            else:
                c = "|/-\\"[int(p.life * 14) & 3]
            if p.x >= 0 and p.y >= 0:
                xi = int(p.x + .5); yi = int(p.y + .5)
                if xi < W and 1 <= yi < H - 1:
                    i = yi * W + xi
                    ch[i] = c; fg[i] = col; dirty.append(i)
            keep.append(p)
        self.parts = keep

    def run_blasts(self, dt):
        ramp = " .:+*#%@"
        kb = []
        for b in self.blasts:
            b[2] += dt
            if b[2] >= b[3]:
                continue
            u = b[2] / b[3]
            r = b[4] * (.4 + .6 * math.sqrt(u))
            lut = b[5]
            for yy in range(int(b[1] - r * .5) - 1, int(b[1] + r * .5) + 2):
                for xx in range(int(b[0] - r) - 1, int(b[0] + r) + 2):
                    d = ((xx - b[0]) / r) ** 2 + ((yy - b[1]) * 2 / r) ** 2
                    if d < 1:
                        it = (1 - d) * (1 - u) ** .7 + random.random() * .15
                        if it > .08:
                            self.put(xx, yy, ramp[min(7, int(it * 8))], lut[min(23, int((1 - min(1, it)) * 23))])
            kb.append(b)
        self.blasts = kb
        kr = []
        for b in self.rings:
            b[2] += dt
            if b[2] >= b[3]:
                continue
            u = b[2] / b[3]
            r = b[4] * math.sqrt(u)
            lut = b[5]
            for k in range(int(10 + r * 3)):
                a = k * TAU / int(10 + r * 3)
                self.put(int(b[0] + math.cos(a) * r), int(b[1] + math.sin(a) * r * .5),
                         "o" if u < .5 else ".", lut[int(u * 20)])
            kr.append(b)
        self.rings = kr

    def run_bullets(self, dt):
        keep = []
        for b in self.bullets:
            b.t += dt / b.dur
            if b.t >= 1.0:
                self.impact(b)
                continue
            hx, hy = self.bez(b.pts, b.t)
            self.glow(hx, hy, 5, 2.5, NEON_KEYS[0] if False else (255, 220, 180), .5)
            lut = b.lut
            for j in range(b.n):
                tt = b.t - b.tl * j / b.n
                if tt < 0:
                    break
                x, y = self.bez(b.pts, tt)
                if j == 0:
                    self.put(int(x + .5), int(y + .5), "@", 0xFFFFFF)
                else:
                    x2, y2 = self.bez(b.pts, tt + .01)
                    self.put(int(x + .5), int(y + .5), dir_char(x2 - x, y2 - y),
                             lut[min(23, int(j / b.n * 20))])
            b.acc += abs(hx - b.x) + abs(hy - b.y)
            b.x, b.y = hx, hy
            if b.acc > 2.5:
                b.acc = 0
                self.add(P(hx, hy, 0, 0, random.uniform(.35, .6), lut, 1, 0, 1))
            keep.append(b)
        self.bullets = keep

    def run_homing(self, dt):
        keep = []
        for h in self.homing:
            h[7] += dt
            dx, dy = h[4] - h[0], h[5] - h[1]
            h[2] += (16 * dx - 3.2 * h[2]) * dt
            h[3] += (16 * dy - 3.2 * h[3]) * dt
            sp = math.hypot(h[2], 2 * h[3])
            if sp > 100:
                h[2] *= 100 / sp; h[3] *= 100 / sp
            h[0] += h[2] * dt; h[1] += h[3] * dt
            if dx * dx + 4 * dy * dy < 2.5 or h[7] > 1.8:
                j = h[6]
                if self.phase == "form":
                    self.set_want(j, 1.0)
                    for n in self.nb[j][:2]:
                        self.set_want(n, .9)
                for _ in range(4):
                    a = random.uniform(0, TAU)
                    self.add(P(h[4], h[5], math.cos(a) * 14, math.sin(a) * 7, .35, h[8], 1.5, 0, 0))
                continue
            self.put(int(h[0] + .5), int(h[1] + .5), "*", 0xFFFFFF)
            self.add(P(h[0], h[1], 0, 0, .3, h[8], 1, 0, 1))
            keep.append(h)
        self.homing = keep

    # ---- output
    def flush(self):
        W = self.W
        ch, fg, bg = self.ch, self.fg, self.bg
        pch, pfg, pbg = self.pch, self.pfg, self.pbg
        cur = set(self.dirty)
        cand = sorted(cur | self.prev_dirty)
        self.prev_dirty = cur
        out = []
        lfg = lbg = -1
        last = -2
        for i in cand:
            c = ch[i]; f = fg[i]; b = bg[i]
            if c == pch[i] and b == pbg[i] and (f == pfg[i] or c == " "):
                continue
            pch[i] = c; pfg[i] = f; pbg[i] = b
            if i != last + 1 or i % W == 0:
                out.append("\x1b[%d;%dH" % (i // W + 1, i % W + 1))
            if b != lbg:
                out.append("\x1b[48;2;%d;%d;%dm" % (b >> 16, (b >> 8) & 255, b & 255)); lbg = b
            if c != " " and f != lfg:
                out.append("\x1b[38;2;%d;%d;%dm" % (f >> 16, (f >> 8) & 255, f & 255)); lfg = f
            out.append(c)
            last = i
        if not out:
            return ""
        return "\x1b[?2026h" + "".join(out) + "\x1b[?2026l"

    def adapt(self, ms):
        if ms > 17.5:
            self.quality = max(.3, self.quality - .04)
        elif ms < 12:
            self.quality = min(1.0, self.quality + .01)


# ------------------------------------------------------------------ main
def pace(target):
    r = target - time.perf_counter()
    if r > .003:
        time.sleep(r - .002)
    while time.perf_counter() < target:
        pass


def headless(args):
    w, h = (int(v) for v in args.size.split("x"))
    sc = Scene(w, h)
    n = args.bench or args.dump
    tot = worst = 0.0
    for _ in range(n):
        t0 = time.perf_counter()
        sc.update(1 / 60); sc.draw(1 / 60); s = sc.flush()
        d = time.perf_counter() - t0
        tot += d; worst = max(worst, d)
    if args.dump:
        for y in range(h):
            print("".join(sc.ch[y * w:(y + 1) * w]))
    print("avg %.2f ms  worst %.2f ms  last-frame bytes %d  phase %s" %
          (tot / n * 1000, worst * 1000, len(s), sc.phase), file=sys.stderr)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", type=int, default=0)
    ap.add_argument("--dump", type=int, default=0)
    ap.add_argument("--size", default="120x40")
    ap.add_argument("--fps", type=int, default=60)
    args = ap.parse_args()
    if args.bench or args.dump:
        return headless(args)
    term = Term()
    try:
        W, H = term.size()
        sc = Scene(W, H)
        target = 1.0 / args.fps
        last = nxt = time.perf_counter()
        frame = 0
        avg = 16.0
        while True:
            now = time.perf_counter()
            dt = min(.05, now - last); last = now
            if term.quit_pressed():
                break
            frame += 1
            if frame % 20 == 0:
                s = term.size()
                if s != (W, H):
                    W, H = s
                    term.write("\x1b[0m\x1b[2J")
                    sc = Scene(W, H)
            if W < 50 or H < 18:
                term.write("\x1b[2J\x1b[1;1HPlease enlarge the terminal (min 50x18)")
                time.sleep(.2)
                continue
            t0 = time.perf_counter()
            sc.update(dt); sc.draw(dt)
            out = sc.flush()
            if out:
                term.write(out)
            ms = (time.perf_counter() - t0) * 1000
            avg = avg * .95 + ms * .05
            sc.adapt(avg)
            if dt > 0:
                sc.fps = sc.fps * .9 + .1 / dt
            nxt += target
            if nxt < time.perf_counter() - .1:
                nxt = time.perf_counter()
            pace(nxt)
    except KeyboardInterrupt:
        pass
    finally:
        term.close()


if __name__ == "__main__":
    main()
