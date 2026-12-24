#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - one original picture, drawn in code.

A focused Shiba Inu barista (teal cap + apron, curled tail, tongue out,
eyes locked on the cup) pours a thin milk stream from a tilted steel
pitcher into an oversized ceramic cup, where it lands as a cream heart
rosetta with tiny shiba ears. A wall clock, a sweat drop and a queue of
waiting cups sell the "sprint" without cluttering the one clear moment.

Pure Pillow, no network, no assets. Rendered at 3x supersampling and
downscaled to a 1024x1024 PNG (<= 1 MiB) at /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 3
W = H = 1024
INK = (74, 44, 28)
CREAM = (255, 246, 231)
ORANGE = (222, 126, 52)
TEAL = (24, 105, 102)
TEAL_D = (16, 78, 78)
PINK = (244, 150, 150)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default()


class Canvas:
    """Draw in 1024-space on a supersampled image."""

    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), (247, 227, 195))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, b):
        return [v * S for v in b]

    def pts(self, p):
        return [(x * S, y * S) for x, y in p]

    def ellipse(self, b, fill, outline=None, width=0):
        self.d.ellipse(self.box(b), fill=fill, outline=outline,
                       width=max(1, width * S) if width else 1)

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rrect(self, b, rad, fill, outline=None, width=0):
        self.d.rounded_rectangle(self.box(b), radius=rad * S, fill=fill,
                                 outline=outline,
                                 width=max(1, width * S) if width else 1)

    def rect(self, b, fill, outline=None, width=0):
        self.d.rectangle(self.box(b), fill=fill, outline=outline,
                         width=max(1, width * S) if width else 1)

    def poly(self, p, fill, outline=None, width=0):
        self.d.polygon(self.pts(p), fill=fill)
        if outline and width:
            self.line(p + [p[0]], outline, width, joint="curve")

    def line(self, p, fill, width, joint=None):
        self.d.line(self.pts(p), fill=fill, width=max(1, int(width * S)),
                    joint=joint)

    def arc(self, b, a0, a1, fill, width):
        self.d.arc(self.box(b), a0, a1, fill=fill,
                   width=max(1, int(width * S)))

    def pieslice(self, b, a0, a1, fill, outline=None, width=0):
        self.d.pieslice(self.box(b), a0, a1, fill=fill, outline=outline,
                        width=max(1, width * S) if width else 1)

    def text(self, xy, s, size, fill, anchor="mm"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=font(size), fill=fill,
                    anchor=anchor)

    def heart(self, cx, cy, r, fill, outline=None, width=0):
        pts = []
        for i in range(61):
            t = 2 * math.pi * i / 60
            x = 16 * math.sin(t) ** 3
            y = (13 * math.cos(t) - 5 * math.cos(2 * t)
                 - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + x * r / 16, cy - y * r / 16))
        self.poly(pts, fill, outline, width)

    def bean(self, cx, cy, r, angle):
        layer = Image.new("RGBA", (int(r * 4 * S), int(r * 4 * S)),
                          (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        c = r * 2 * S
        ld.ellipse([c - r * S, c - r * 0.72 * S, c + r * S, c + r * 0.72 * S],
                   fill=(110, 66, 38), outline=INK, width=3 * S)
        ld.arc([c - r * 0.8 * S, c - r * 0.55 * S, c + r * 0.8 * S,
                c + r * 0.55 * S], 15, 165, fill=(74, 44, 28), width=3 * S)
        layer = layer.rotate(angle, resample=Image.BICUBIC)
        self.img.paste(layer, (int((cx - r * 2) * S), int((cy - r * 2) * S)),
                       layer)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def sparkle(self, cx, cy, r, fill=(255, 196, 64)):
        pts = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
               (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
               (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
               (cx - r * 0.28, cy - r * 0.28)]
        self.poly(pts, fill, INK, 3)

    def glow(self, cx, cy, r, rgba):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                   fill=rgba)
        layer = layer.filter(ImageFilter.GaussianBlur(20 * S))
        base = self.img.convert("RGBA")
        self.img = Image.alpha_composite(base, layer).convert("RGB")
        self.d = ImageDraw.Draw(self.img, "RGBA")


def background(c):
    for y in range(H):
        t = y / H
        col = tuple(int(a + (b - a) * t)
                    for a, b in zip((250, 232, 200), (238, 196, 146)))
        c.d.line([(0, y * S), (W * S, y * S)], fill=col)
    c.rrect([150, 70, 830, 860], 300, (244, 205, 158))     # cafe arch
    c.rrect([185, 105, 795, 860], 270, (248, 218, 175))
    c.glow(770, 720, 330, (255, 190, 110, 70))
    # wall clock: the sprint deadline
    c.circle(118, 128, 72, CREAM, INK, 7)
    c.circle(118, 128, 58, (255, 251, 240))
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.line([(118 + 46 * math.sin(a), 128 - 46 * math.cos(a)),
                (118 + 54 * math.sin(a), 128 - 54 * math.cos(a))], INK, 5)
    c.line([(118, 128), (118, 86)], INK, 8)
    c.line([(118, 128), (152, 142)], (214, 70, 60), 8)
    c.circle(118, 128, 8, INK)
    for dy in (-30, 6, 42):
        c.line([(26, 128 + dy), (52, 128 + dy)], (196, 140, 90), 7)
    # shelf with jars
    c.rect([36, 300, 252, 318], (146, 96, 58), INK, 4)
    for x, col in ((58, (214, 110, 92)), (126, (94, 156, 158)),
                   (194, (232, 178, 92))):
        c.rrect([x, 228, x + 46, 300], 10, col, INK, 5)
        c.rrect([x + 4, 214, x + 42, 232], 6, (110, 72, 44), INK, 4)
        c.circle(x + 23, 266, 12, (255, 246, 231, 220))
    # menu board
    c.rrect([782, 52, 978, 272], 22, (34, 66, 64), INK, 7)
    c.rrect([798, 68, 962, 256], 14, None, (255, 246, 231), 3)
    c.text((880, 108), "MENU", 44, CREAM)
    c.line([(828, 140), (932, 140)], (232, 178, 92), 5)
    c.heart(838, 182, 17, PINK)
    c.line([(868, 182), (934, 182)], CREAM, 8)
    c.rrect([820, 212, 856, 238], 6, None, CREAM, 5)
    c.arc([848, 214, 874, 240], -80, 80, CREAM, 5)
    c.line([(886, 226), (934, 226)], CREAM, 8)
    # hanging lamp
    c.line([(700, 0), (700, 62)], INK, 5)
    c.poly([(652, 118), (748, 118), (722, 62), (678, 62)], TEAL, INK, 5)
    c.circle(700, 126, 15, (255, 214, 120), INK, 4)
    c.glow(700, 150, 120, (255, 205, 110, 55))


def counter(c):
    c.rect([0, 828, 1024, 1024], (150, 98, 60))
    c.rect([0, 812, 1024, 848], (176, 120, 74), INK, 5)
    for x in range(128, 1024, 128):
        c.line([(x, 852), (x, 1024)], (122, 78, 46), 5)
    c.rect([0, 848, 1024, 862], (122, 78, 46))
    # croissant on a plate
    c.ellipse([52, 872, 300, 930], CREAM, INK, 5)
    c.ellipse([86, 880, 266, 920], (240, 228, 208))
    c.poly([(105, 900), (128, 862), (168, 848), (205, 852), (240, 872),
            (252, 900), (225, 912), (140, 914)], (222, 160, 84), INK, 5)
    for x0, x1 in ((140, 152), (176, 182), (212, 206)):
        c.line([(x0, 862), (x1, 904)], (178, 116, 54), 6)
    # queue of waiting cups on saucers: the sprint
    for i, x in enumerate((326, 404, 482)):
        y = 756 - i * 6
        c.ellipse([x - 8, y + 52, x + 76, y + 72], CREAM, INK, 4)
        c.poly([(x, y), (x + 64, y), (x + 56, y + 54), (x + 8, y + 54)],
               (255, 251, 240), INK, 5)
        c.arc([x + 54, y + 8, x + 86, y + 44], -80, 80, INK, 5)
        c.ellipse([x + 2, y - 8, x + 62, y + 10], (122, 76, 44), INK, 3)
        c.heart(x + 32, y + 30, 11, (214, 110, 92))
    c.bean(620, 930, 26, 25)
    c.bean(676, 962, 24, -30)
    c.bean(150, 972, 24, 55)
    c.bean(952, 968, 25, -15)


def shiba(c):
    # curled tail: a filled curl overlapping the body so it reads attached
    c.circle(252, 624, 98, ORANGE, INK, 8)
    c.circle(252, 624, 58, (248, 218, 175), INK, 5)
    c.arc([176, 548, 328, 700], 160, 430, CREAM, 30)
    c.poly([(306, 690), (352, 756), (272, 758)], ORANGE, INK, 6)
    # torso: cream shirt + teal apron
    c.poly([(330, 560), (600, 560), (632, 830), (298, 830)],
           (255, 244, 222), INK, 7)
    c.poly([(356, 556), (574, 556), (610, 830), (320, 830)], TEAL, INK, 7)
    c.line([(392, 556), (420, 486)], TEAL_D, 26)
    c.line([(538, 556), (510, 486)], TEAL_D, 26)
    c.rrect([398, 652, 512, 734], 16, TEAL_D, INK, 5)      # pocket
    c.line([(398, 676), (512, 676)], (232, 178, 92), 5)
    c.heart(455, 706, 20, (255, 205, 110))
    c.rrect([486, 584, 564, 634], 10, CREAM, INK, 5)       # name tag
    c.circle(525, 616, 12, ORANGE)
    for dx in (-18, -6, 6, 18):
        c.circle(525 + dx, 598, 6, ORANGE)
    # left arm + paw on the counter (round-capped outlined stroke)
    for col, wd in ((INK, 84), ((255, 244, 222), 66)):
        c.line([(338, 592), (306, 680), (298, 752)], col, wd)
        for px, py in ((338, 592), (306, 680), (298, 752)):
            c.circle(px, py, wd // 2, col)
    c.line([(314, 698), (302, 740)], TEAL, 68)
    c.ellipse([238, 760, 356, 826], ORANGE, INK, 7)
    c.ellipse([268, 782, 326, 818], CREAM)
    for x in (282, 302, 322):
        c.line([(x, 766), (x, 786)], INK, 5)
    # ears
    c.poly([(268, 300), (300, 92), (420, 196)], ORANGE, INK, 8)
    c.poly([(300, 262), (322, 150), (382, 204)], PINK)
    c.poly([(668, 300), (636, 92), (516, 196)], ORANGE, INK, 8)
    c.poly([(636, 262), (614, 150), (554, 204)], PINK)
    # head + blaze + muzzle
    c.ellipse([238, 168, 698, 580], ORANGE, INK, 8)
    c.poly([(448, 196), (488, 196), (478, 360), (458, 360)], CREAM)
    c.ellipse([318, 372, 618, 566], CREAM, INK, 6)
    # cap with brim
    c.pieslice([292, 96, 644, 330], 180, 360, TEAL, INK, 8)
    c.ellipse([470, 196, 724, 252], TEAL_D, INK, 7)
    c.circle(468, 104, 17, (255, 205, 110), INK, 5)
    c.heart(468, 168, 24, (255, 205, 110))
    # focused brows + eyes locked down-right on the pour
    c.line([(330, 322), (420, 344)], INK, 15)
    c.line([(606, 322), (516, 344)], INK, 15)
    for cx in (388, 548):
        c.ellipse([cx - 42, 356, cx + 42, 440], (255, 255, 255), INK, 6)
        c.circle(cx + 17, 412, 24, (40, 26, 20))
        c.circle(cx + 25, 402, 8, (255, 255, 255))
    c.ellipse([430, 446, 506, 496], (52, 34, 28), INK, 5)  # nose
    c.ellipse([452, 456, 482, 472], (140, 110, 100))
    c.line([(468, 496), (468, 520)], INK, 6)
    c.arc([420, 492, 468, 540], 20, 110, INK, 6)
    c.rrect([474, 508, 528, 576], 26, (244, 128, 152), INK, 6)  # tongue
    c.line([(501, 522), (501, 556)], (214, 92, 118), 5)
    c.ellipse([292, 452, 368, 492], (244, 150, 150, 150))  # blush
    c.ellipse([568, 452, 644, 492], (244, 150, 150, 150))
    drop = [(676 + 26 * math.sin(t) * math.sin(t / 2) ** 3,
             372 - 44 * math.cos(t)) for t in
            [i * math.pi / 24 for i in range(49)]]
    c.poly(drop, (130, 200, 240), INK, 5)                  # sweat drop
    c.circle(664, 388, 7, (255, 255, 255))


def pour(c):
    # right arm with a real outline: ink under-stroke, cream over it
    for col, wd in ((INK, 82), ((255, 244, 222), 64)):
        c.line([(588, 636), (684, 628), (776, 592)], col, wd)
        for px, py in ((588, 636), (684, 628), (776, 592)):
            c.circle(px, py, wd // 2, col)
    c.line([(636, 632), (680, 628)], TEAL, 66)             # cuff
    # steel pitcher tilted toward the cup: slanted opening, beak spout
    body = [(730, 512), (772, 466), (844, 452), (876, 486), (886, 584),
            (860, 650), (792, 666), (738, 646), (712, 580), (714, 540)]
    c.poly(body, (176, 192, 206), INK, 8)
    c.poly([(730, 512), (792, 472), (802, 658), (738, 646), (712, 580),
            (714, 540)], (210, 224, 236))                  # highlight side
    c.poly([(720, 540), (742, 646), (702, 628), (660, 584)],
           (150, 168, 184), INK, 7)                        # spout beak
    tilt = math.radians(-14)
    top = [(800 + 78 * math.cos(t) * math.cos(tilt)
            - 26 * math.sin(t) * math.sin(tilt),
            476 + 78 * math.cos(t) * math.sin(tilt)
            + 26 * math.sin(t) * math.cos(tilt))
           for t in [i * math.pi / 30 for i in range(61)]]
    c.poly(top, (255, 251, 240), INK, 6)                   # milk surface
    c.arc([830, 486, 946, 630], -78, 82, INK, 17)          # handle
    c.arc([830, 486, 946, 630], -78, 82, (120, 138, 156), 9)
    c.ellipse([848, 528, 936, 612], ORANGE, INK, 7)        # gripping paw
    c.ellipse([872, 556, 924, 600], CREAM)
    for x in (880, 900, 918):
        c.line([(x, 534), (x, 556)], INK, 5)
    stream = [(666, 592), (682, 586), (758, 724), (744, 730)]
    c.poly(stream, (255, 251, 240), (178, 152, 122), 4)    # milk stream
    for x, y, r in ((700, 652, 6), (726, 694, 5), (686, 618, 5)):
        c.circle(x, y, r, (255, 251, 240), (214, 196, 170), 2)


def cup(c):
    c.ellipse([586, 866, 954, 932], CREAM, INK, 6)         # saucer
    c.ellipse([646, 880, 894, 920], (238, 226, 204))
    c.arc([862, 722, 978, 848], -82, 82, INK, 26)          # handle
    c.arc([862, 722, 978, 848], -82, 82, TEAL, 14)
    # deep ceramic bowl: sides curve down to a small foot
    left = [(600, 742), (606, 800), (632, 852), (678, 884), (730, 894)]
    right = [(810, 894), (862, 884), (908, 852), (934, 800), (940, 742)]
    c.poly(left + right, TEAL, INK, 8)
    c.poly([(618, 798), (922, 798), (906, 838), (634, 838)], CREAM)
    c.circle(770, 826, 11, TEAL)                           # paw emblem
    for dx in (-19, -6, 6, 19):
        c.circle(770 + dx, 810, 6, TEAL)
    c.ellipse([646, 884, 894, 906], TEAL_D, INK, 5)        # foot
    c.ellipse([592, 688, 948, 796], CREAM, INK, 8)         # rim
    c.ellipse([614, 700, 926, 784], (122, 76, 44), (92, 54, 30), 4)
    for side in (-1, 1):                                  # rosetta leaves
        for i in range(3):
            cx = 770 + side * (72 + i * 30)
            cy = 728 + i * 11
            c.ellipse([cx - 19, cy - 8, cx + 19, cy + 8], (243, 222, 190))
    c.heart(770, 740, 50, (255, 244, 220))                 # latte heart
    c.heart(770, 740, 32, (250, 226, 188))
    for x0 in (656,):                                      # one steam curl
        pts = [(x0 + 13 * math.sin(i / 2.4), 668 - i * 12) for i in range(6)]
        c.line(pts, (210, 196, 178, 190), 9)
    c.sparkle(952, 660, 16)


def main():
    c = Canvas()
    background(c)
    shiba(c)
    counter(c)
    pour(c)
    cup(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    img = c.img.resize((W, H), Image.LANCZOS)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, optimize=True)
    print(f"wrote {path} {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
