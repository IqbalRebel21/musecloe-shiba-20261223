#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - one original picture, drawn in code.

A focused Shiba Inu barista (teal cap and apron, curled tail, tongue
out, eyes locked on the cup) pours one thin milk stream from a tilted
steel pitcher into an oversized ceramic cup, where it lands as a cream
heart rosetta. A wall clock, a sweat drop and a queue of waiting cups
sell the sprint; the menu board and string lights keep the cafe warm.

Pure Python standard library only: a small scanline rasterizer
(polygons, ellipses, thick curves, alpha blending) renders at 2x
supersampling, box-downscales, and writes a 1024x1024 PNG (<= 1 MiB)
with zlib/struct to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
No Pillow, no network, no assets, no external fonts.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # output edge, in pixels
W = H = SIZE * SS      # internal buffer edge

INK = (84, 48, 30)
CREAM = (255, 243, 219)
FUR = (228, 134, 55)
FUR_D = (196, 102, 38)
FUR_L = (244, 168, 92)
TEAL = (20, 108, 103)
TEAL_D = (13, 76, 76)
TEAL_L = (52, 148, 140)
RED = (205, 66, 55)
PINK = (246, 158, 152)
STEEL = (196, 210, 218)
STEEL_D = (128, 150, 163)
COFFEE = (122, 72, 38)
COFFEE_D = (94, 52, 26)
WOOD = (166, 106, 62)
WOOD_D = (128, 78, 44)


class Canvas:
    """RGB rasterizer; all drawing coordinates are in 1024-space."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, color, alpha=255):
        """Fill one internal-resolution row segment [x0, x1)."""
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W, int(x1))
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        if alpha >= 255:
            self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
        else:
            inv = 255 - alpha
            r, g, b = color
            buf = self.buf
            for _ in range(x0, x1):
                buf[i] = (r * alpha + buf[i] * inv) // 255
                buf[i + 1] = (g * alpha + buf[i + 1] * inv) // 255
                buf[i + 2] = (b * alpha + buf[i + 2] * inv) // 255
                i += 3

    def rect(self, x, y, w, h, color, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color, alpha)

    def vgrad(self, y0, y1, top, bottom):
        """Vertical gradient band across the full width."""
        span_y = max(1.0, y1 - y0)
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / span_y
            col = tuple(int(top[k] + (bottom[k] - top[k]) * t)
                        for k in range(3))
            self.span(yy, 0, W, col)

    # -- shapes --------------------------------------------------------
    def poly(self, pts, color, alpha=255):
        """Scanline polygon fill (even-odd), pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y_lo = max(0, int(min(ys)))
        y_hi = min(H - 1, int(max(ys)))
        n = len(p)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = p[i]
                x2, y2 = p[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        if rot:
            pts = []
            ca, sa = math.cos(rot), math.sin(rot)
            for i in range(56):
                a = 2 * math.pi * i / 56
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                pts.append((cx + ex * ca - ey * sa,
                            cy + ex * sa + ey * ca))
            self.poly(pts, color, alpha)
            return
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)

    def ell_o(self, cx, cy, rx, ry, color, w=6, ink=INK, rot=0.0):
        """Ellipse with an ink outline."""
        self.ellipse(cx, cy, rx + w, ry + w, ink, rot=rot)
        self.ellipse(cx, cy, rx, ry, color, rot=rot)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, p, q, w, color, alpha=255):
        """Thick segment with round caps."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * w / 2, dx / length * w / 2
        self.poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
                    (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)],
                   color, alpha)
        self.circle(p[0], p[1], w / 2, color, alpha)
        self.circle(q[0], q[1], w / 2, color, alpha)

    def curve(self, pts, w, color, alpha=255, closed=False):
        """Thick polyline through pts (already sampled if curved)."""
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a, b, w, color, alpha)

    def bezier(self, p0, p1, p2, w, color, alpha=255, steps=28):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        self.curve(pts, w, color, alpha)
        return pts

    def arc(self, cx, cy, rx, ry, a0, a1, w, color, alpha=255, steps=36):
        pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.curve(pts, w, color, alpha)
        return pts

    def stroke_poly(self, pts, w, color, alpha=255):
        self.curve(pts, w, color, alpha, closed=True)

    def rrect(self, x, y, w, h, r, color, alpha=255):
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -math.pi / 2),
                           (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, math.pi / 2),
                           (x + r, y + r, math.pi)):
            for i in range(9):
                a = a0 + (math.pi / 2) * i / 8
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, color, alpha)
        return pts

    def rrect_o(self, x, y, w, h, r, color, lw=6, ink=INK):
        self.rrect(x - lw, y - lw, w + 2 * lw, h + 2 * lw, r + lw, ink)
        return self.rrect(x, y, w, h, r, color)

    def heart(self, cx, cy, s, color, alpha=255):
        """Heart of half-width s, centred near (cx, cy)."""
        pts = []
        for i in range(64):
            t = 2 * math.pi * i / 64
            hx = 16 * math.sin(t) ** 3
            hy = (13 * math.cos(t) - 5 * math.cos(2 * t)
                  - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + hx * s / 16, cy - hy * s / 16))
        self.poly(pts, color, alpha)
        return pts

    # -- lettering: tiny hand-built stroke font -------------------------
    GLYPHS = {
        "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
        "B": [[(0, 0), (0, 6)], [(0, 0), (2.8, 0), (4, 1.4), (2.8, 3),
                                  (0, 3)],
              [(0, 3), (3, 3), (4, 4.5), (3, 6), (0, 6)]],
        "C": [[(4, 1.2), (2.6, 0.1), (1.1, 0.6), (0.1, 2), (0.1, 4),
               (1.1, 5.4), (2.6, 5.9), (4, 4.8)]],
        "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
        "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
        "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
        "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)],
              [(0.6, 6), (3.4, 6)]],
        "L": [[(0, 0), (0, 6), (4, 6)]],
        "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
        "O": [[(1.2, 0.2), (2.8, 0.2), (3.9, 1.6), (3.9, 4.4),
               (2.8, 5.8), (1.2, 5.8), (0.1, 4.4), (0.1, 1.6),
               (1.2, 0.2)]],
        "P": [[(0, 6), (0, 0), (2.9, 0), (4, 1.5), (2.9, 3), (0, 3)]],
        "R": [[(0, 6), (0, 0), (2.9, 0), (4, 1.5), (2.9, 3), (0, 3)],
              [(2.1, 3), (4, 6)]],
        "S": [[(4, 1.1), (2.6, 0.1), (1.1, 0.5), (0.1, 1.9), (0.9, 3),
               (3.1, 3.5), (3.9, 4.6), (2.9, 5.8), (1.1, 5.9),
               (0, 4.9)]],
        "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
        "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
        " ": [],
    }

    def text(self, s, cx, y, unit, color, alpha=255):
        """Centred stroke-font text; unit = px per glyph grid step."""
        advance = 5.4 * unit
        x = cx - (len(s) * advance - 1.4 * unit) / 2
        for ch in s.upper():
            for stroke in self.GLYPHS.get(ch, []):
                pts = [(x + gx * unit, y + gy * unit) for gx, gy in stroke]
                self.curve(pts, max(2.2, unit * 0.92), color, alpha)
            x += advance

    def text_width(self, s, unit):
        return len(s) * 5.4 * unit - 1.4 * unit

    # -- output ----------------------------------------------------------
    def save_png(self, path):
        """Box-downscale SSx and write a 1024x1024 RGB PNG."""
        raw = bytearray()
        buf = self.buf
        for oy in range(SIZE):
            raw.append(0)  # filter: none
            rows = [(oy * SS + k) * W * 3 for k in range(SS)]
            for ox in range(SIZE):
                r = g = b = 0
                base = ox * SS * 3
                for row in rows:
                    i = row + base
                    for k in range(SS):
                        j = i + k * 3
                        r += buf[j]
                        g += buf[j + 1]
                        b += buf[j + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE,
                                            8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)


# ---------------------------------------------------------------- scene
def paw(c, cx, cy, s, color):
    c.ellipse(cx, cy + 0.35 * s, 0.62 * s, 0.48 * s, color)
    for dx, dy in ((-0.72, -0.28), (-0.25, -0.62), (0.25, -0.62),
                   (0.72, -0.28)):
        c.ellipse(cx + dx * s, cy + dy * s, 0.24 * s, 0.32 * s, color)


def small_cup(c, cx, cy, s, body):
    """A waiting cup with a heart, centred at (cx, cy)."""
    c.ellipse(cx, cy + 0.62 * s, 0.95 * s, 0.16 * s, CREAM)
    c.stroke_poly([(cx - 0.95 * s, cy + 0.62 * s),
                   (cx + 0.95 * s, cy + 0.62 * s)], 3, INK)
    cup = [(cx - 0.72 * s, cy - 0.42 * s), (cx + 0.72 * s, cy - 0.42 * s),
           (cx + 0.55 * s, cy + 0.55 * s), (cx - 0.55 * s, cy + 0.55 * s)]
    c.poly(cup, body)
    c.stroke_poly(cup, 5, INK)
    c.arc(cx + 0.78 * s, cy + 0.05 * s, 0.3 * s, 0.34 * s,
          -1.25, 1.25, 9, INK)
    c.arc(cx + 0.78 * s, cy + 0.05 * s, 0.3 * s, 0.34 * s,
          -1.25, 1.25, 4.5, body)
    c.ellipse(cx, cy - 0.42 * s, 0.72 * s, 0.2 * s, COFFEE)
    c.heart(cx, cy - 0.42 * s, 0.3 * s, CREAM)
    c.bezier((cx - 0.25 * s, cy - 0.85 * s), (cx - 0.55 * s, cy - 1.2 * s),
             (cx - 0.2 * s, cy - 1.55 * s), 5, (255, 255, 255), alpha=170)
    c.bezier((cx + 0.3 * s, cy - 0.85 * s), (cx + 0.05 * s, cy - 1.2 * s),
             (cx + 0.4 * s, cy - 1.55 * s), 5, (255, 255, 255), alpha=170)


def draw():
    c = Canvas()

    # cafe wall, warm gradient, wainscot, floor shadow behind counter
    c.vgrad(0, 1024, (255, 240, 214), (247, 198, 152))
    for x in range(64, 1024, 128):
        c.rect(x, 0, 3, 700, (238, 205, 168))
    c.rect(0, 688, 1024, 14, (214, 158, 108))
    c.rect(0, 702, 1024, 130, (240, 196, 152))

    # string lights across the top
    for sag, y0 in ((46, 6),):
        pts = []
        for i in range(65):
            x = i * 1024 / 64
            y = y0 + sag * math.sin(math.pi * (x % 256) / 256)
            pts.append((x, y))
        c.curve(pts, 3.5, INK)
        for i, x in enumerate(range(64, 1024, 128)):
            y = y0 + sag * math.sin(math.pi * (x % 256) / 256)
            bulb = [(255, 205, 92), (246, 140, 120), (120, 205, 190)][i % 3]
            c.line((x, y), (x, y + 14), 4, INK)
            c.circle(x, y + 26, 17, bulb, alpha=90)
            c.ell_o(x, y + 26, 10, 12, bulb, w=3)

    # menu board, top left
    c.rrect_o(30, 78, 196, 212, 16, TEAL_D, lw=7)
    c.rrect(44, 92, 168, 184, 10, (18, 92, 90))
    c.text("LATTE", 128, 114, 6.7, CREAM)
    c.text("ART", 128, 180, 7.4, (255, 205, 92))
    c.heart(128, 252, 17, PINK)
    for i, wd in enumerate((58, 44, 58)):
        c.line((128 - wd, 272 + i * 0), (128 + wd, 272), 0.1, CREAM)
    c.line((76, 268), (180, 268), 4, (170, 220, 210), alpha=200)

    # wall clock selling the sprint, top right
    c.circle(902, 150, 74, INK)
    c.circle(902, 150, 66, CREAM)
    for i in range(12):
        a = i * math.pi / 6
        c.line((902 + 52 * math.sin(a), 150 - 52 * math.cos(a)),
               (902 + 60 * math.sin(a), 150 - 60 * math.cos(a)), 5, INK)
    c.line((902, 150), (902, 102), 9, INK)          # minute hand up
    c.line((902, 150), (944, 168), 9, INK)          # hour hand
    c.line((902, 150), (862, 186), 5, RED)          # second hand racing
    c.circle(902, 150, 9, RED)
    c.arc(902, 150, 88, 88, -2.5, -1.7, 6, RED)
    c.arc(902, 150, 88, 88, -1.35, -0.75, 6, RED)

    # shelf with jars, right wall
    c.rrect_o(742, 292, 252, 16, 6, WOOD, lw=5)
    for jx, jh, fill in ((786, 62, COFFEE), (856, 78, (214, 150, 84)),
                         (930, 56, CREAM)):
        c.rrect_o(jx - 30, 292 - jh, 60, jh, 10, (232, 240, 238), lw=5)
        c.rrect(jx - 23, 292 - jh + 20, 46, jh - 27, 7, fill)
        c.rrect_o(jx - 33, 292 - jh - 14, 66, 16, 6, TEAL, lw=4)

    # curled tail behind the body on the left: a donut curl, cream tip
    c.line((268, 700), (196, 656), 78, INK)     # tail base into the body
    c.line((268, 700), (196, 656), 64, FUR)
    c.arc(152, 618, 80, 74, 0.5, 0.5 + 2 * math.pi, 70, INK, steps=64)
    c.arc(152, 618, 80, 74, 0.5, 0.5 + 2 * math.pi, 56, FUR, steps=64)
    c.arc(152, 618, 80, 74, -2.75, -1.55, 56, CREAM, steps=24)
    c.arc(152, 618, 80, 74, -2.75, -1.55, 42, (255, 248, 230), steps=24)
    c.arc(152, 618, 50, 45, 0.9, 3.6, 6, FUR_D, alpha=150, steps=32)

    # body: shirt, then teal apron over it
    body = [(268, 560), (560, 560), (612, 860), (216, 860)]
    c.poly(body, (250, 228, 196))
    c.stroke_poly(body, 7, INK)
    apron = [(318, 600), (512, 600), (552, 862), (278, 862)]
    c.poly(apron, TEAL)
    c.stroke_poly(apron, 7, INK)
    c.line((318, 600), (352, 540), 20, TEAL_D)      # apron straps
    c.line((512, 600), (478, 540), 20, TEAL_D)
    c.line((300, 700), (532, 700), 6, TEAL_D)       # waist seam
    c.rrect_o(368, 736, 96, 84, 12, TEAL_L, lw=5)   # pocket
    paw(c, 416, 776, 26, CREAM)
    # red neckerchief
    c.poly([(352, 548), (478, 548), (415, 640)], RED)
    c.stroke_poly([(352, 548), (478, 548), (415, 640)], 6, INK)
    c.circle(415, 556, 17, (168, 44, 38))
    c.circle(415, 556, 17, RED)

    # ears (triangles with cream inners), behind the cap line
    for ear, inner in (
            ([(238, 268), (252, 84), (392, 196)],
             [(272, 232), (282, 138), (356, 198)]),
            ([(592, 268), (578, 84), (438, 196)],
             [(558, 232), (548, 138), (474, 198)])):
        c.poly(ear, FUR)
        c.stroke_poly(ear, 8, INK)
        c.poly(inner, (250, 196, 168))
        c.stroke_poly(inner, 4, FUR_D)

    # head
    c.ell_o(415, 372, 222, 198, FUR, w=8)
    # cream cheeks / muzzle (urajiro), one big soft shape
    c.ellipse(415, 452, 158, 112, CREAM)
    c.ellipse(300, 420, 74, 84, CREAM)
    c.ellipse(530, 420, 74, 84, CREAM)
    c.ellipse(415, 372, 222, 198, FUR, alpha=0)     # keep stack honest
    # cream brow dots, a shiba signature
    c.ellipse(322, 300, 34, 20, CREAM, rot=-0.25)
    c.ellipse(508, 300, 34, 20, CREAM, rot=0.25)
    # forehead shading tuft
    c.bezier((372, 196), (415, 168), (458, 196), 16, FUR_D)

    # cap: teal dome, brim reaching toward the cup, paw badge
    dome = []
    for i in range(33):
        a = math.pi + math.pi * i / 32
        dome.append((415 + 196 * math.cos(a), 262 + 128 * math.sin(a)))
    dome += [(611, 262), (219, 262)]
    c.poly(dome, TEAL)
    c.curve(dome, 8, INK, closed=True)
    c.line((415, 140), (415, 262), 5, TEAL_D)
    c.line((320, 162), (338, 262), 5, TEAL_D)
    c.line((510, 162), (492, 262), 5, TEAL_D)
    c.ellipse(415, 140, 20, 13, TEAL_D)
    c.ell_o(560, 268, 118, 27, TEAL_D, w=7, rot=0.10)   # brim
    c.ellipse(560, 262, 104, 19, TEAL, rot=0.10)
    paw(c, 415, 208, 24, CREAM)

    # face: eyes locked down-right on the cup, brows knotted
    for ex in (322, 508):
        c.ellipse(ex, 382, 30, 38, (52, 30, 20))
        c.circle(ex + 11, 396, 10, (255, 255, 255))     # glint toward cup
        c.circle(ex - 9, 366, 6, (255, 255, 255), alpha=200)
        c.arc(ex, 382, 34, 42, math.pi * 1.08, math.pi * 1.92, 8, INK)
    c.line((272, 322), (356, 348), 15, INK)             # concentrated brows
    c.line((558, 322), (474, 348), 15, INK)
    # nose, mouth, tongue out in concentration
    c.ell_o(415, 462, 37, 27, (52, 30, 20), w=5)
    c.ellipse(402, 452, 13, 8, (255, 255, 255), alpha=190, rot=-0.4)
    c.line((415, 488), (415, 508), 7, INK)
    c.bezier((415, 508), (382, 532), (348, 520), 7, INK)
    c.bezier((415, 508), (448, 534), (484, 522), 7, INK)
    tongue = [(440, 516), (492, 510), (498, 566), (472, 592),
              (444, 574)]
    c.poly(tongue, PINK)
    c.stroke_poly(tongue, 6, INK)
    c.line((470, 522), (472, 572), 5, (214, 110, 112))
    # blush + sweat drop (the sprint is real)
    c.ellipse(262, 466, 40, 24, PINK, alpha=150, rot=-0.2)
    c.ellipse(572, 466, 40, 24, PINK, alpha=150, rot=0.2)
    drop = [(664, 296), (682, 330), (694, 358), (686, 384), (664, 394),
            (642, 384), (634, 358), (646, 330)]
    c.poly(drop, (120, 200, 235))
    c.stroke_poly(drop, 5, (62, 130, 175))
    c.circle(652, 356, 8, (255, 255, 255), alpha=220)

    # counter: top surface, then plank front
    c.poly([(0, 824), (1024, 824), (1024, 884), (0, 884)], WOOD)
    c.rect(0, 884, 1024, 140, WOOD_D)
    c.line((0, 824), (1024, 824), 8, INK)
    c.line((0, 884), (1024, 884), 6, INK)
    for x in range(96, 1024, 128):
        c.line((x, 892), (x, 1016), 5, (104, 62, 34))
    for x in range(40, 1024, 170):
        c.line((x, 852), (x + 92, 852), 4, (140, 86, 48))

    # left paw resting on the counter, towel over the wrist
    c.bezier((292, 640), (232, 740), (238, 812), 76, INK)
    c.bezier((292, 640), (232, 740), (238, 812), 62, FUR)
    # (bar towel removed in review: it read as a stray tag by the cup)
    c.ell_o(252, 848, 52, 34, CREAM, w=7)
    c.line((228, 828), (228, 852), 5, FUR_D)
    c.line((254, 824), (254, 850), 5, FUR_D)
    c.line((280, 828), (280, 852), 5, FUR_D)

    # queue of waiting cups + croissant, left of the counter
    small_cup(c, 104, 792, 62, RED)
    c.ellipse(392, 866, 86, 20, CREAM)
    c.stroke_poly([(306, 866), (478, 866)], 4, INK)
    for dx, s in ((-44, 34), (0, 44), (44, 34)):
        c.ell_o(392 + dx, 848, s, s * 0.62, (222, 158, 82), w=5,
                rot=dx / 160)
    c.arc(392, 848, 30, 20, 0.3, 2.8, 5, (176, 112, 52))

    # right arm reaching out with the pitcher
    c.bezier((560, 620), (668, 580), (726, 500), 80, INK)
    c.bezier((560, 620), (668, 580), (726, 500), 66, FUR)

    # oversized cup, foreground right: handle, body, coffee, latte art
    cup_cx, cup_top = 685, 700
    c.arc(cup_cx + 238, 792, 58, 74, -1.35, 1.35, 40, INK)
    c.arc(cup_cx + 238, 792, 58, 74, -1.35, 1.35, 26, TEAL_D)
    c.ellipse(cup_cx, 914, 268, 40, INK)
    c.ellipse(cup_cx, 908, 262, 38, CREAM)
    c.ellipse(cup_cx, 904, 196, 26, (238, 222, 196))
    body_pts = []
    for i in range(25):                     # left wall, rim to base
        t = i / 24
        x = cup_cx - 228 + 66 * (t ** 1.6)
        body_pts.append((x, cup_top + 196 * t))
    for i in range(1, 25):                  # right wall, base to rim
        t = 1 - i / 24
        x = cup_cx + 228 - 66 * (t ** 1.6)
        body_pts.append((x, cup_top + 196 * t))
    grow = [(cup_cx + (x - cup_cx) * 1.035, 798 + (y - 798) * 1.045)
            for x, y in body_pts]
    c.poly(grow, INK)
    c.poly(body_pts, TEAL)
    c.poly([(cup_cx - 214, 742), (cup_cx - 168, 742),
            (cup_cx - 150, 880), (cup_cx - 186, 880)],
           (255, 255, 255), alpha=52)       # glaze highlight
    c.line((cup_cx - 196, 838), (cup_cx + 196, 838), 7, TEAL_D)
    paw(c, cup_cx, 800, 34, CREAM)
    # coffee surface and the heart rosetta
    c.ellipse(cup_cx, cup_top, 230, 58, INK)
    c.ellipse(cup_cx, cup_top, 222, 52, CREAM)
    c.ellipse(cup_cx, cup_top, 206, 45, COFFEE)
    c.ellipse(cup_cx, cup_top, 206, 45, COFFEE_D, alpha=0)
    c.arc(cup_cx, cup_top, 182, 37, 0.15, math.pi - 0.15, 6,
          (150, 96, 52), alpha=160)
    for dx, dy, rot in ((-92, 8, -0.5), (-62, 20, -0.35), (92, 8, 0.5),
                        (62, 20, 0.35)):
        c.ellipse(cup_cx + dx, cup_top + dy, 30, 11, CREAM, rot=rot)
    c.heart(cup_cx, cup_top - 2, 62, CREAM)
    c.heart(cup_cx, cup_top - 2, 40, (246, 226, 192))

    # tilted steel pitcher in the paw, spout over the cup
    pitcher = [(700, 402), (852, 348), (896, 502), (748, 566)]
    c.poly(pitcher, STEEL)
    c.stroke_poly(pitcher, 8, INK)
    c.poly([(700, 402), (852, 348), (866, 398), (716, 452)],
           (226, 236, 240))
    c.poly([(748, 566), (896, 502), (884, 540), (762, 594)], STEEL_D)
    spout = [(700, 402), (628, 458), (700, 490), (716, 452)]
    c.poly(spout, STEEL)
    c.stroke_poly(spout, 7, INK)
    c.ellipse(776, 375, 80, 22, (222, 233, 238), rot=-0.34)  # steel rim
    c.arc(776, 375, 80, 22, 0.2, 2.9, 5, STEEL_D, alpha=180)
    c.arc(884, 452, 44, 62, -1.3, 1.3, 22, INK)              # handle
    c.arc(884, 452, 44, 62, -1.3, 1.3, 12, STEEL_D)
    c.line((742, 470), (856, 424), 6, STEEL_D, alpha=170)
    # paw gripping the pitcher
    c.ell_o(742, 528, 54, 44, CREAM, w=7, rot=-0.3)
    for dx in (-26, 0, 26):
        c.line((742 + dx, 500), (738 + dx, 532), 5, FUR_D)
    # one clean milk stream, spout tip to the heart
    c.bezier((640, 462), (660, 570), (678, 668), 13, (214, 190, 160))
    c.bezier((640, 462), (660, 570), (678, 668), 8, (255, 252, 244))
    c.ellipse(cup_cx - 4, cup_top - 8, 15, 5, (255, 252, 244), alpha=200)
    # steam curls off the finished pour
    for sx in (566,):
        c.bezier((sx, 652), (sx - 22, 612), (sx + 6, 574), 8,
                 (255, 255, 255), alpha=140)

    # scattered coffee beans on the counter
    for bx, by, rot in ((492, 862, 0.5), (70, 884, -0.6),
                        (180, 884, 0.4)):
        c.ell_o(bx, by, 17, 12, COFFEE_D, w=3, rot=rot)
        c.line((bx - 12 * math.cos(rot), by - 12 * math.sin(rot)),
               (bx + 12 * math.cos(rot), by + 12 * math.sin(rot)),
               4, (70, 40, 20))

    # soft vignette corners
    for cx, cy in ((0, 0), (1024, 0), (0, 1024), (1024, 1024)):
        c.circle(cx, cy, 300, (120, 66, 32), alpha=26)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw().save_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
