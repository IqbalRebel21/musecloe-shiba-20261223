#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint — one focused pour, drawn with PIL.
1024x1024 PNG to /output/entry.png (falls back to ./output/entry.png)."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 3
W = H = 1024
img = Image.new("RGB", (W * S, H * S), (247, 217, 176))
d = ImageDraw.Draw(img, "RGBA")
INK = (74, 44, 26)
CREAM = (255, 243, 220)
ORANGE = (232, 138, 58)
ORANGE_D = (199, 104, 38)
TEAL = (47, 111, 106)
TEAL_D = (34, 84, 82)

def P(x, y): return (x * S, y * S)
def box(x0, y0, x1, y1): return [x0 * S, y0 * S, x1 * S, y1 * S]
def ell(b, fill, outline=None, w=6):
    d.ellipse(box(*b), fill=fill, outline=outline, width=w * S if outline else 1)
def rrect(b, r, fill, outline=None, w=6):
    d.rounded_rectangle(box(*b), radius=r * S, fill=fill,
                        outline=outline, width=w * S if outline else 1)
def line(pts, fill, w=6):
    d.line([P(x, y) for x, y in pts], fill=fill, width=w * S, joint="curve")
def poly(pts, fill, outline=None, w=6):
    d.polygon([P(x, y) for x, y in pts], fill=fill)
    if outline:
        d.line([P(x, y) for x, y in pts] + [P(*pts[0])], fill=outline,
               width=w * S, joint="curve")
def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return out
def curve(pts, fill, w=6):
    """Smooth polyline through pts via Catmull-Rom-ish bezier segments."""
    if len(pts) < 3:
        line(pts, fill, w); return
    allp = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i-1], ext[i], ext[i+1], ext[i+2]
        c1 = (p1[0] + (p2[0]-p0[0])/6, p1[1] + (p2[1]-p0[1])/6)
        c2 = (p2[0] - (p3[0]-p1[0])/6, p2[1] - (p3[1]-p1[1])/6)
        allp += bez(p1, c1, c2, p2, 16)
    line(allp, fill, w)
def heart(cx, cy, s, fill, outline=None, w=5):
    pts = []
    for i in range(61):
        t = 2 * math.pi * i / 60
        x = 16 * math.sin(t)**3
        y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, fill, outline, w)
def font(sz, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
        p = base + name
        if os.path.exists(p):
            return ImageFont.truetype(p, sz * S)
    return ImageFont.load_default()
def text(x, y, s, sz, fill, anchor="mm"):
    d.text(P(x, y), s, font=font(sz), fill=fill, anchor=anchor)

# ---------- background: warm cafe wall ----------
for y in range(H):
    t = y / H
    c = (int(250 - 26*t), int(222 - 44*t), int(182 - 52*t))
    d.line([(0, y*S), (W*S, y*S)], fill=c, width=S)
# big arch niche behind the shiba
arch = [(120, 820), (120, 330)] + bez((120,330),(120,120),(300,52),(470,52)) \
     + bez((470,52),(650,52),(800,140),(800,330)) + [(800, 820)]
poly(arch, (243, 186, 128))
arch2 = [(152, 820), (152, 340)] + bez((152,340),(152,152),(312,84),(470,84)) \
      + bez((470,84),(632,84),(768,162),(768,340)) + [(768, 820)]
poly(arch2, (250, 205, 155))
# sun dots pattern on arch (subtle)
for gx in range(200, 760, 92):
    for gy in range(140, 760, 92):
        if (gx // 92 + gy // 92) % 2 == 0:
            ell((gx-7, gy-7, gx+7, gy+7), (244, 190, 132, 130))

# menu board top-right: word + icons + chalk lines, no small text
rrect((742, 58, 978, 292), 18, (52, 66, 62), INK, 7)
rrect((758, 74, 962, 276), 12, None, (220, 230, 210), 3)
text(860, 112, "MENU", 40, (255, 240, 205))
line([(792, 142), (928, 142)], (255, 205, 130), 5)
heart(800, 182, 17, (255, 170, 150))
line([(832, 182), (930, 182)], (235, 240, 225), 9)
# little cup icon
poly([(784, 214), (816, 214), (812, 242), (788, 242)], None, (235, 240, 225), 5)
d.arc(box(810, 218, 832, 238), -70, 80, fill=(235, 240, 225), width=5*S)
line([(832, 228), (930, 228)], (235, 240, 225), 9)
line([(782, 262), (880, 262)], (200, 215, 200), 8)

# shelf top-left with jars + plant
rrect((36, 238, 252, 258), 8, (146, 94, 56), INK, 6)
for jx, jc in ((62, (214, 120, 84)), (126, (94, 150, 140)), (190, (232, 180, 92))):
    rrect((jx, 168, jx+48, 240), 12, jc, INK, 6)
    rrect((jx+4, 152, jx+44, 172), 7, (120, 78, 48), INK, 5)
    ell((jx+12, 196, jx+36, 220), (255, 243, 220, 200))
# pendant lights
for lx in (150,):
    line([(lx, 0), (lx, 66)], INK, 5)
    poly([(lx-46, 118), (lx+46, 118), (lx+20, 66), (lx-20, 66)], (64, 96, 92), INK, 6)
    ell((lx-17, 106, lx+17, 140), (255, 214, 130), INK, 5)
    ell((lx-58, 96, lx+58, 168), (255, 220, 140, 46))
# framed paw print on right wall
rrect((884, 352, 976, 452), 12, CREAM, INK, 6)
ell((916, 396, 946, 426), ORANGE_D)
for tx in (908, 924, 940, 954):
    ell((tx-7, 374, tx+7, 392), ORANGE_D)

# ---------- curled tail (breed cue), left of body ----------
tail = bez((238, 700), (120, 680), (96, 540), (176, 486)) \
     + bez((176, 486), (238, 444), (306, 486), (292, 552)) \
     + bez((292, 552), (282, 606), (226, 618), (206, 576))
poly(tail, ORANGE, INK, 7)
tail_in = bez((212, 640), (150, 612), (146, 528), (196, 500)) \
        + bez((196, 500), (240, 476), (272, 510), (256, 552))
curve(tail_in, CREAM, 26)
curve(tail_in, INK, 4)

# ---------- body: shirt + apron ----------
body = bez((300, 830), (292, 640), (330, 540), (420, 512)) \
     + bez((420, 512), (540, 512), (600, 590), (612, 830))
poly(body, (255, 248, 232), INK, 7)
# apron
apron = [(352, 830), (366, 606), (420, 560), (520, 560), (566, 612), (578, 830)]
poly(apron, TEAL, INK, 7)
line([(392, 592), (420, 512)], TEAL_D, 20)   # straps
line([(540, 592), (516, 512)], TEAL_D, 20)
line([(392, 592), (420, 512)], INK, 4)
line([(540, 592), (516, 512)], INK, 4)
rrect((408, 700, 524, 788), 14, TEAL_D, INK, 6)          # pocket
line([(408, 724), (524, 724)], (255, 214, 130), 5)
heart(466, 756, 17, (255, 214, 130))                      # pocket heart stitch
# name tag with paw
rrect((512, 620, 584, 668), 10, CREAM, INK, 5)
ell((538, 640, 558, 658), ORANGE_D)
for tx in (534, 546, 558):
    ell((tx-5, 628, tx+5, 640), ORANGE_D)
# neckerchief knot
poly([(428, 516), (504, 516), (466, 576)], (214, 92, 70), INK, 6)
ell((450, 506, 482, 538), (190, 74, 56), INK, 5)

# ---------- head ----------
# ears first
for ex, flip in ((268, 1), (664, -1)):
    ear = [(ex, 300), (ex + 34*flip, 118), (ex + 128*flip, 196),
           (ex + 150*flip, 300)]
    # rounded-ish ear via beziers
    pts = bez(ear[0], (ex+8*flip, 190), (ex+22*flip, 140), ear[1]) \
        + bez(ear[1], (ex+78*flip, 140), (ex+122*flip, 168), ear[2]) \
        + bez(ear[2], (ex+150*flip, 240), (ex+152*flip, 272), ear[3])
    poly(pts, ORANGE, INK, 7)
    inner = bez((ex+38*flip, 272), (ex+44*flip, 196), (ex+52*flip, 162),
                (ex+58*flip, 158)) \
          + bez((ex+58*flip, 158), (ex+96*flip, 182), (ex+116*flip, 214),
                (ex+120*flip, 262))
    poly(inner, (248, 178, 160))
# skull + cheeks (big, focal)
head = bez((466, 168), (330, 168), (252, 262), (256, 392)) \
     + bez((256, 392), (258, 500), (348, 566), (466, 566)) \
     + bez((466, 566), (584, 566), (674, 500), (676, 392)) \
     + bez((676, 392), (680, 262), (602, 168), (466, 168))
poly(head, ORANGE, INK, 8)
# cream muzzle / cheeks mask
mask = bez((466, 356), (386, 356), (322, 420), (330, 486)) \
     + bez((330, 486), (338, 544), (398, 566), (466, 566)) \
     + bez((466, 566), (534, 566), (594, 544), (602, 486)) \
     + bez((602, 486), (610, 420), (546, 356), (466, 356))
poly(mask, CREAM)
curve(bez((330, 486), (338, 544), (398, 566), (466, 566)), INK, 5)
curve(bez((466, 566), (534, 566), (594, 544), (602, 486)), INK, 5)
# forehead cream blaze + cheek tufts
blaze = bez((466, 196), (440, 262), (444, 318), (466, 356)) \
      + bez((466, 356), (488, 318), (492, 262), (466, 196))
poly(blaze, (255, 236, 205))
# (cheek fur is implied by the cream mask edge — no separate tufts)
# barista flat cap between the ears
cap = bez((330, 238), (344, 150), (420, 112), (466, 112)) \
    + bez((466, 112), (520, 112), (590, 150), (602, 238)) \
    + bez((602, 238), (520, 206), (412, 206), (330, 238))
poly(cap, TEAL, INK, 7)
curve(bez((330, 238), (412, 206), (520, 206), (602, 238)), TEAL_D, 16)
# cap brim toward the cup (right)
brim = bez((520, 222), (600, 200), (664, 216), (676, 240)) \
     + bez((676, 240), (612, 252), (552, 244), (520, 222))
poly(brim, TEAL_D, INK, 6)
ell((452, 100, 480, 128), (255, 214, 130), INK, 5)   # cap button
heart(466, 168, 15, (255, 214, 130))                  # cap heart badge
# concentrated brows, angled down toward nose
line([(350, 318), (420, 336)], INK, 12)
line([(582, 318), (512, 336)], INK, 12)
# eyes looking down-right at the cup
for ex in (392, 540):
    ell((ex-30, 352, ex+30, 404), (255, 255, 255), INK, 6)
    ell((ex-4, 366, ex+30, 402), (46, 28, 18))
    ell((ex+12, 370, ex+24, 382), (255, 255, 255))
# nose + mouth + concentration tongue
nose = bez((432, 446), (436, 424), (496, 424), (500, 446)) \
     + bez((500, 446), (496, 472), (436, 472), (432, 446))
poly(nose, (52, 32, 24), INK, 5)
ell((448, 432, 472, 444), (255, 255, 255, 170))
curve([(466, 470), (466, 492), (440, 504)], INK, 6)
curve([(466, 492), (492, 504), (516, 496)], INK, 6)
tongue = bez((492, 498), (524, 492), (540, 514), (528, 540)) \
       + bez((528, 540), (518, 560), (492, 556), (488, 532)) \
       + bez((488, 532), (486, 516), (488, 506), (492, 498))
poly(tongue, (244, 130, 150), INK, 6)
line([(510, 512), (512, 542)], (214, 96, 120), 5)
# blush + sweat drop of effort (humor)
ell((306, 452, 368, 486), (244, 150, 120, 150))
ell((564, 452, 626, 486), (244, 150, 120, 150))
drop = bez((652, 300), (636, 332), (636, 356), (652, 362)) \
     + bez((652, 362), (668, 356), (668, 332), (652, 300))
poly(drop, (140, 205, 235), INK, 5)
ell((644, 336, 654, 350), (255, 255, 255, 200))

# ---------- counter ----------
poly([(0, 800), (1024, 800), (1024, 862), (0, 862)], (176, 116, 72), INK, 7)
line([(0, 800), (1024, 800)], (214, 156, 102), 10)
poly([(0, 862), (1024, 862), (1024, 1024), (0, 1024)], (128, 80, 50))
for px in range(64, 1024, 128):
    line([(px, 868), (px, 1024)], (104, 62, 38), 6)
line([(0, 862), (1024, 862)], INK, 7)
# teal tile strip on counter front
for tx in range(28, 1000, 84):
    rrect((tx, 892, tx+58, 946), 10, (58, 120, 112, 160))
# left paw resting on counter (steadying, concentration)
ell((282, 776, 392, 838), ORANGE, INK, 7)
for fx in (318, 348, 378):
    line([(fx, 792), (fx-4, 818)], INK, 5)
ell((306, 800, 368, 830), CREAM)

# ---------- right arm reaching to pitcher ----------
arm = bez((592, 612), (680, 646), (772, 632), (836, 596)) \
    + bez((836, 596), (850, 634), (796, 674), (712, 686)) \
    + bez((712, 686), (644, 692), (596, 664), (592, 612))
poly(arm, ORANGE, INK, 7)
# shirt cuff at the shoulder end of the arm
cuff = bez((592, 612), (624, 622), (640, 650), (632, 684)) \
     + bez((632, 684), (606, 676), (592, 648), (592, 612))
poly(cuff, (255, 248, 232), INK, 6)

# ---------- cup (foreground hero) + saucer ----------
ell((540, 842, 892, 912), (90, 52, 30, 90))                    # shadow
ell((548, 830, 884, 902), (255, 250, 238), INK, 7)             # saucer
ell((592, 842, 840, 890), (238, 222, 196))
# handle behind body right
d.arc(box(806, 724, 902, 822), -78, 96, fill=INK, width=30*S)
d.arc(box(806, 724, 902, 822), -78, 96, fill=(255, 250, 238), width=18*S)
# cup body
cup = bez((566, 738), (574, 822), (624, 872), (716, 872)) \
    + bez((716, 872), (808, 872), (858, 822), (866, 738))
poly(cup + [(866, 738), (566, 738)], (255, 250, 238), INK, 7)
# teal band + paw print on cup
band = bez((578, 792), (640, 830), (792, 830), (854, 792)) \
     + bez((854, 792), (846, 824), (820, 848), (790, 860)) \
     + bez((790, 860), (700, 878), (640, 864), (606, 842)) \
     + bez((606, 842), (588, 826), (580, 810), (578, 792))
poly(band, TEAL)
# rim + coffee surface (ellipse = latte art canvas)
ell((558, 692, 874, 782), (255, 250, 238), INK, 7)
ell((580, 702, 852, 772), (122, 72, 40))
ell((596, 708, 836, 766), (150, 94, 52))
# rosetta leaves flanking the heart
for lx, ly, sgn in ((652, 744, -1), (780, 744, 1)):
    leaf = bez((lx, ly), (lx + 30*sgn, ly - 16), (lx + 44*sgn, ly - 2),
               (lx + 34*sgn, ly + 10)) \
         + bez((lx + 34*sgn, ly + 10), (lx + 18*sgn, ly + 14),
               (lx + 4*sgn, ly + 8), (lx, ly))
    poly(leaf, (255, 240, 214))
    curve([(lx + 4*sgn, ly + 2), (lx + 20*sgn, ly - 2), (lx + 36*sgn, ly + 4)],
          (150, 94, 52), 4)
for dx, dy in ((630, 724), (802, 724), (648, 760), (784, 760)):
    ell((dx-8, dy-5, dx+8, dy+5), (255, 240, 214))
# THE heart — big, cream, unmistakable (squashed for ellipse perspective)
heart_pts = []
for i in range(61):
    t = 2 * math.pi * i / 60
    x = 16 * math.sin(t)**3
    y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
    heart_pts.append((716 + x * 3.4, 738 - y * 1.9))
poly(heart_pts, (255, 244, 220))
ell((688, 716, 706, 726), (255, 255, 255))
# crema swirl arcs
d.arc(box(612, 712, 700, 758), 100, 300, fill=(255, 230, 196), width=6*S)
d.arc(box(736, 712, 824, 758), -120, 80, fill=(255, 230, 196), width=6*S)
# paw print on the cup's white band (drawn after rim so it stays visible)
ell((700, 792, 732, 814), TEAL_D)
for tx in (694, 710, 726, 740):
    ell((tx-7, 776, tx+7, 792), TEAL_D)

# ---------- pitcher, tilted, pouring ----------
# body: tilted trapezoid, spout low-left toward cup heart
pitch = [(668, 612), (700, 520), (726, 486), (828, 512), (852, 600),
         (820, 668), (724, 664), (682, 640)]
poly(pitch, (196, 206, 214), INK, 7)
# milk surface at tilted mouth
mouth = bez((700, 520), (726, 486), (800, 488), (828, 512)) \
      + bez((828, 512), (786, 536), (728, 538), (700, 520))
poly(mouth, (255, 250, 238), INK, 6)
# steel shading + highlight
poly([(724, 664), (760, 540), (800, 548), (820, 668)], (168, 182, 194))
line([(716, 556), (700, 632)], (240, 248, 252), 12)
# spout lip
poly([(656, 632), (700, 520), (726, 540), (700, 626), (676, 644)],
     (214, 224, 232), INK, 6)
# handle right + gripping paw over it
d.arc(box(822, 528, 902, 632), -80, 100, fill=INK, width=26*S)
d.arc(box(822, 528, 902, 632), -80, 100, fill=(150, 164, 178), width=15*S)
ell((816, 540, 892, 612), ORANGE, INK, 7)
for fx in (840, 862):
    line([(fx, 552), (fx-6, 592)], INK, 5)
ell((832, 572, 876, 604), CREAM)

# ---------- milk stream: spout -> heart ----------
stream = bez((682, 622), (694, 668), (706, 700), (714, 726)) \
       + bez((714, 726), (722, 700), (712, 660), (700, 630))
poly(stream, (255, 250, 238))
curve(bez((688, 626), (700, 670), (708, 700), (714, 724)), (255, 255, 255), 5)
# splash ripples + droplets where stream lands
ell((688, 722, 744, 742), None, (255, 240, 214), 5)
for dx, dy, r in ((676, 706, 7), (752, 700, 6), (736, 682, 5), (694, 684, 5)):
    ell((dx-r, dy-r, dx+r, dy+r), (255, 250, 238), INK, 3)
# sparkles of a perfect pour
for sx, sy, ss in ((640, 520, 13), (806, 448, 14)):
    poly([(sx, sy-ss), (sx+ss//3, sy-ss//3), (sx+ss, sy), (sx+ss//3, sy+ss//3),
          (sx, sy+ss), (sx-ss//3, sy+ss//3), (sx-ss, sy), (sx-ss//3, sy-ss//3)],
         (255, 206, 92), INK, 3)
# steam curls from cup
for sx in (606,):
    curve([(sx, 684), (sx-20, 642), (sx+12, 604), (sx-10, 566)],
          (255, 255, 255, 165), 15)

# ---------- foreground props: croissant plate + beans ----------
ell((84, 884, 330, 946), (90, 52, 30, 80))
ell((92, 872, 322, 936), (255, 250, 238), INK, 6)
cro = bez((128, 896), (150, 848), (216, 832), (262, 858)) \
    + bez((262, 858), (292, 876), (286, 904), (252, 908)) \
    + bez((252, 908), (200, 922), (142, 918), (128, 896))
poly(cro, (222, 156, 84), INK, 6)
for cx in (168, 206, 242):
    curve([(cx, 852), (cx-8, 880), (cx-2, 906)], (178, 112, 54), 7)
for bx, by, ang in ((430, 912, 20), (478, 934, -30), (920, 922, 40),
                    (964, 890, -15), (396, 946, 55)):
    bean = Image.new("RGBA", (64*S, 64*S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bean)
    bd.ellipse(box(8, 18, 56, 46), fill=(110, 66, 38), outline=INK, width=5*S)
    bd.line([P(14, 32), P(50, 32)], fill=(74, 44, 26), width=5*S)
    bean = bean.rotate(ang, resample=Image.BICUBIC, center=(32*S, 32*S))
    img.paste(bean, (int((bx-32)*S), int((by-32)*S)), bean)
d = ImageDraw.Draw(img, "RGBA")
# soft warm vignette corners
vig = Image.new("L", (W*S, H*S), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse(box(-260, -260, 1284, 1284), fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(90*S))
dark = Image.new("RGB", (W*S, H*S), (120, 70, 40))
img = Image.composite(img, Image.blend(img, dark, 0.35), vig)

out = img.resize((W, H), Image.LANCZOS)
os.makedirs("/output", exist_ok=True)
try:
    out.save("/output/entry.png", optimize=True)
    print("wrote /output/entry.png")
except OSError:
    os.makedirs("output", exist_ok=True)
    out.save("output/entry.png", optimize=True)
    print("wrote output/entry.png")
