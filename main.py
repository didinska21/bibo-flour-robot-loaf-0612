#!/usr/bin/env python3
"""Bibo the flour-dusted kitchen robot, proudly lifting a lopsided sourdough.
Pure-stdlib renderer: supersampled framebuffer -> box downscale -> PNG via zlib.
"""
import math, os, random, struct, zlib

S = 2                 # supersample factor
W = H = 1024 * S
fb = bytearray(W * H * 3)
rng = random.Random(61214)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H and a > 0:
        i = (y * W + x) * 3
        if a >= 1.0:
            fb[i], fb[i+1], fb[i+2] = c[0], c[1], c[2]
        else:
            fb[i]   = clamp(fb[i]   + (c[0] - fb[i])   * a)
            fb[i+1] = clamp(fb[i+1] + (c[1] - fb[i+1]) * a)
            fb[i+2] = clamp(fb[i+2] + (c[2] - fb[i+2]) * a)

def mix(c1, c2, t):
    return tuple(clamp(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

def span(y, x0, x1, c, a=1.0):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    if x1 < x0 or not (0 <= y < H): return
    if a >= 1.0:
        i = (y * W + x0) * 3
        fb[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1): blend(x, y, c, a)

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0, grad=None):
    """grad: (top_color, bottom_color) vertical in local space."""
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    cs, sn = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    for y in range(int(cy-ext), int(cy+ext)+1):
        dy = y - cy
        # quick reject rows outside rotated extent approx handled per-pixel
        for x in range(int(cx-ext), int(cx+ext)+1):
            dx = x - cx
            lx = dx*cs + dy*sn
            ly = -dx*sn + dy*cs
            q = (lx/rx)**2 + (ly/ry)**2
            if q <= 1.0:
                col = mix(grad[0], grad[1], ly/ry*0.5+0.5) if grad else c
                # soft rim light bottom-right, shade top-left handled by grad
                blend(x, y, col, a)

def rrect(x0, y0, x1, y1, r, c, a=1.0, grad=None):
    x0, y0, x1, y1, r = x0*S, y0*S, x1*S, y1*S, r*S
    for y in range(int(y0), int(y1)+1):
        t = (y - y0) / max(1, (y1 - y0))
        col = mix(grad[0], grad[1], t) if grad else c
        inset = 0
        if y < y0 + r:   inset = r - math.sqrt(max(0, r*r - (y-y0-r)**2))
        elif y > y1 - r: inset = r - math.sqrt(max(0, r*r - (y-y1+r)**2))
        span(y, x0+inset, x1-inset, col, a)

def poly(pts, c, a=1.0, grad=None):
    pts = [(x*S, y*S) for x, y in pts]
    ys = [p[1] for p in pts]; y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1+1):
        xs = []
        for i in range(n):
            xa, ya = pts[i]; xb, yb = pts[(i+1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(xa + (y-ya) * (xb-xa) / (yb-ya))
        if len(xs) >= 2:
            xs.sort()
            col = mix(grad[0], grad[1], (y-y0)/max(1, y1-y0)) if grad else c
            for k in range(0, len(xs)-1, 2):
                span(y, xs[k], xs[k+1], col, a)

def capsule(x0, y0, x1, y1, r, c, a=1.0, grad=None):
    x0, y0, x1, y1, r = x0*S, y0*S, x1*S, y1*S, r*S
    dx, dy = x1-x0, y1-y0; L2 = dx*dx + dy*dy or 1
    for y in range(int(min(y0, y1)-r-1), int(max(y0, y1)+r+2)):
        for x in range(int(min(x0, x1)-r-1), int(max(x0, x1)+r+2)):
            t = max(0.0, min(1.0, ((x-x0)*dx + (y-y0)*dy) / L2))
            px, py = x0 + t*dx, y0 + t*dy
            d = math.hypot(x-px, y-py)
            if d <= r:
                col = mix(grad[0], grad[1], t) if grad else c
                shade = 1.0 - 0.25 * (d/r) ** 2
                blend(x, y, tuple(clamp(v*shade) for v in col), a)

def arc(cx, cy, r, a0, a1, wdt, c, a=1.0):
    steps = max(24, int(abs(a1-a0) * r))
    for i in range(steps+1):
        t = a0 + (a1-a0) * i / steps
        ellipse(cx + r*math.cos(t), cy + r*math.sin(t), wdt, wdt, c, a)

def splatter(cx, cy, spread, n, rmax, c, a=0.9):
    for _ in range(n):
        ang = rng.uniform(0, 6.283); d = spread * math.sqrt(rng.random())
        r = rng.uniform(1.5, rmax)
        ellipse(cx + d*math.cos(ang), cy + d*math.sin(ang)*0.8, r, r*0.85, c, a*rng.uniform(0.5, 1))

# ---------- palette ----------
CREAM   = (252, 240, 220); CREAM_D = (232, 205, 170)
TEAL    = (38, 74, 78);    TEAL_D  = (22, 46, 52)
AMBER   = (255, 196, 64);  AMBER_L = (255, 232, 150)
CRUST   = (196, 116, 44);  CRUST_D = (140, 72, 26); CRUST_L = (238, 170, 92)
WOOD    = (172, 112, 62);  WOOD_D  = (128, 78, 40)
WHITE   = (255, 252, 246)
APRON   = (250, 246, 236); APRON_D = (226, 214, 192)
BLUSH   = (244, 150, 130)
SAGE    = (140, 168, 140)

# ---------- background: warm kitchen ----------
for y in range(H):
    t = y / H
    col = mix((250, 222, 178), (238, 168, 116), t) if t < 0.78 else mix((196, 122, 74), (160, 92, 52), (t-0.78)/0.22)
    span(y, 0, W-1, col)
# window glow, upper left
ellipse(215, 215, 300, 300, (255, 240, 200), 0.35)
rrect(70, 70, 360, 400, 26, None, grad=((255, 246, 214), (250, 214, 150)))
rrect(70, 70, 360, 400, 26, (255, 252, 240), 0.0)
for xx in (70, 206, 348): rrect(xx, 70, xx+12, 400, 5, (196, 140, 92))
rrect(70, 228, 360, 240, 5, (196, 140, 92))
rrect(58, 392, 372, 414, 8, WOOD, grad=(WOOD, WOOD_D))
# little plant on sill
ellipse(320, 372, 26, 30, SAGE); ellipse(298, 384, 20, 22, (118, 150, 118))
poly([(302, 388), (340, 388), (334, 416), (308, 416)], (196, 96, 64))
# shelf right with jars (soft silhouettes)
rrect(756, 486, 992, 506, 6, WOOD, grad=(WOOD, WOOD_D))
for jx, jw, jh, jc in [(776, 48, 78, (214, 160, 110)), (838, 42, 60, (190, 140, 96)),
                       (892, 52, 88, (222, 172, 118)), (952, 38, 66, (200, 148, 100))]:
    rrect(jx, 486-jh, jx+jw, 486, 12, jc, 0.85)
    rrect(jx+6, 486-jh-12, jx+jw-6, 486-jh+2, 6, WOOD_D, 0.85)
# ---------- floor shadow ----------
ellipse(470, 948, 330, 46, (120, 64, 34), 0.35)
ellipse(470, 942, 250, 34, (100, 52, 28), 0.30)

# ---------- ROBOT (Bibo) ----------
# legs / feet
capsule(420, 838, 408, 912, 30, CREAM_D)
capsule(540, 838, 556, 912, 30, CREAM_D)
ellipse(398, 924, 58, 24, TEAL, grad=((52, 96, 100), TEAL_D))
ellipse(570, 924, 58, 24, TEAL, grad=((52, 96, 100), TEAL_D))
# body: rounded trapezoid via stacked ellipses + rrect
rrect(330, 560, 640, 880, 90, None, grad=(CREAM, CREAM_D))
ellipse(485, 575, 155, 60, CREAM)
# belly panel seam
arc(485, 720, 118, math.radians(15), math.radians(165), 3, (210, 182, 140), 0.9)
# apron
poly([(392, 612), (578, 612), (612, 852), (358, 852)], APRON, grad=(APRON, APRON_D))
rrect(392, 600, 578, 632, 14, APRON_D)
capsule(430, 612, 452, 560, 9, APRON_D); capsule(540, 612, 518, 560, 9, APRON_D)
# apron pocket with tiny whisk
rrect(438, 748, 532, 826, 14, (240, 232, 214))
rrect(438, 748, 532, 766, 8, APRON_D)
capsule(512, 752, 532, 700, 5, (150, 150, 158))
arc(538, 684, 17, math.radians(-70), math.radians(250), 3.2, (170, 170, 178))
# flour on apron: big dusting + splatter
ellipse(470, 700, 95, 62, WHITE, 0.16)
ellipse(540, 800, 60, 40, WHITE, 0.15)
splatter(485, 720, 130, 90, 7, WHITE, 0.95)
# neck + head
rrect(452, 528, 518, 578, 12, (196, 168, 130))
rrect(318, 300, 652, 560, 96, None, grad=((255, 246, 228), (236, 210, 172)))
# ear caps
ellipse(322, 438, 30, 44, TEAL, grad=((52, 96, 100), TEAL_D))
ellipse(648, 438, 30, 44, TEAL, grad=((52, 96, 100), TEAL_D))
ellipse(322, 438, 14, 24, AMBER); ellipse(648, 438, 14, 24, AMBER)
# face screen
rrect(356, 338, 614, 528, 74, None, grad=((44, 86, 90), TEAL_D))
# ONE glowing eye, squinting proud: amber dome, pupil glancing up at the loaf
ellipse(485, 418, 116, 86, AMBER, 0.16)          # halo
ellipse(485, 420, 94, 72, AMBER, grad=(AMBER_L, (246, 164, 38)))
ellipse(502, 402, 27, 32, (74, 42, 20))           # pupil looking up-right
ellipse(492, 390, 10, 13, WHITE, 0.95)            # sparkle
ellipse(485, 480, 96, 36, (30, 60, 64))           # lower lid -> squint
arc(485, 462, 92, math.radians(22), math.radians(158), 7, (20, 44, 48))
arc(485, 424, 112, math.radians(198), math.radians(342), 8, AMBER_L, 0.95)  # proud brow
# hopeful proud open smile
ellipse(485, 500, 38, 22, (90, 40, 30))
ellipse(485, 494, 40, 20, (30, 60, 64))
ellipse(485, 506, 25, 11, (214, 110, 96))         # tongue
arc(485, 496, 42, math.radians(18), math.radians(162), 6, AMBER_L)
# blush + flour dusting on face/head
ellipse(392, 478, 30, 17, BLUSH, 0.75)
ellipse(578, 478, 30, 17, BLUSH, 0.75)
ellipse(400, 352, 70, 34, WHITE, 0.42)
ellipse(580, 340, 56, 28, WHITE, 0.40)
splatter(485, 368, 165, 55, 6, WHITE, 0.9)
splatter(485, 330, 150, 60, 7, WHITE, 0.9)

# ---------- arms up, straining ----------
capsule(348, 640, 252, 512, 34, CREAM, grad=(CREAM, CREAM_D))   # left upper
capsule(252, 512, 290, 300, 30, CREAM, grad=(CREAM, CREAM_D))   # left forearm
capsule(622, 640, 736, 522, 34, CREAM, grad=(CREAM, CREAM_D))   # right upper
capsule(736, 522, 768, 402, 30, CREAM, grad=(CREAM, CREAM_D))   # right forearm
splatter(268, 470, 55, 36, 6, WHITE); splatter(740, 500, 55, 36, 6, WHITE)
# ---------- tilted board + lopsided loaf (the joke) ----------
ANG = math.radians(14)   # board tilts down to the right; loaf slides that way
def rotp(cx, cy, dx, dy):
    return (cx + dx*math.cos(ANG) - dy*math.sin(ANG),
            cy + dx*math.sin(ANG) + dy*math.cos(ANG))
BC = (545, 292)           # board centre
# hands under board first (mitts gripping)
for hx, hy in [rotp(*BC, -258, 30), rotp(*BC, 232, 30)]:
    ellipse(hx, hy, 40, 34, TEAL, grad=((52, 96, 100), TEAL_D))
    for f in (-22, 0, 22):
        ellipse(hx+f, hy-26, 13, 17, TEAL)
# board plank
corners = [rotp(*BC, -300, -17), rotp(*BC, 300, -17), rotp(*BC, 300, 17), rotp(*BC, -300, 17)]
poly(corners, WOOD, grad=((196, 136, 80), WOOD_D))
for gy in (-6, 6):
    capsule(*rotp(*BC, -288, gy), *rotp(*BC, 288, gy), 2.4, WOOD_D, 0.55)
# flour dust on board
for fx in range(-260, 281, 36):
    px, py = rotp(*BC, fx + rng.uniform(-8, 8), -19)
    ellipse(px, py, rng.uniform(14, 30), 6, WHITE, 0.75)

# loaf: huge, lopsided, sagging middle, sliding to low (right) end, overhanging
LC = rotp(*BC, 92, -96)  # loaf centre above board
ellipse(LC[0]+10, LC[1]+86, 215, 30, (120, 64, 30), 0.30, rot=ANG)  # contact shadow
# sagging body: two lobes + drooping middle
ellipse(*rotp(*LC, 0, 40), 142, 72, CRUST, rot=ANG, grad=(CRUST_L, CRUST_D))  # sag belly under lobes
ellipse(*rotp(*LC, -112, 8), 112, 84, CRUST, rot=ANG, grad=(CRUST_L, CRUST_D))    # left lobe smaller
ellipse(*rotp(*LC, 112, -14), 140, 102, CRUST, rot=ANG, grad=(CRUST_L, CRUST_D))  # right lobe HUGE
# drooping drip lobe overhanging board edge (comedy slide)
ellipse(*rotp(*LC, 226, 54), 68, 82, CRUST, rot=ANG+0.35, grad=(CRUST_L, CRUST_D))
# crust highlight sheen
ellipse(*rotp(*LC, 84, -78), 118, 40, (252, 205, 140), 0.55, rot=ANG)
ellipse(*rotp(*LC, -128, -52), 62, 26, (252, 205, 140), 0.45, rot=ANG)
# scoring slashes (cream, opening up)
for sx, sy, sr in [(-148, -30, 40), (-48, -56, 48), (60, -78, 54), (170, -58, 44)]:
    px, py = rotp(*LC, sx, sy)
    ellipse(px, py, sr, sr*0.20, (252, 236, 202), rot=ANG-0.55)
# flour dusting on loaf
splatter(LC[0], LC[1]-60, 190, 70, 6, WHITE, 0.8)
# motion / slide marks + flying flour
splatter(760, 180, 150, 60, 7, WHITE, 0.9)
splatter(250, 220, 110, 46, 6, WHITE, 0.85)
for px, py, pr in [(196, 300, 30), (828, 470, 36), (150, 520, 24), (880, 590, 26), (700, 120, 22)]:
    ellipse(px, py, pr, pr*0.72, WHITE, 0.5)
    ellipse(px-pr*0.5, py+6, pr*0.6, pr*0.45, WHITE, 0.45)
    ellipse(px+pr*0.5, py+6, pr*0.6, pr*0.45, WHITE, 0.45)
# warm vignette
for y in range(H):
    for x in range(0, W, 4):
        d = math.hypot(x/W-0.5, y/H-0.46)
        if d > 0.62:
            a = min(0.30, (d-0.62)*0.85)
            for k in range(4): blend(x+k, y, (110, 52, 26), a)

# ---------- downscale + PNG ----------
OW = OH = 1024
out = bytearray(OW*OH*3)
for y in range(OH):
    for x in range(OW):
        r = g = b = 0
        for dy in range(S):
            base = ((y*S+dy)*W + x*S)*3
            for dx in range(S):
                i = base + dx*3
                r += fb[i]; g += fb[i+1]; b += fb[i+2]
        n = S*S; o = (y*OW+x)*3
        out[o], out[o+1], out[o+2] = r//n, g//n, b//n

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)

raw = b"".join(b"\x00" + bytes(out[y*OW*3:(y+1)*OW*3]) for y in range(OH))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", OW, OH, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
try:
    os.makedirs("/output", exist_ok=True)
    path = "/output/entry.png"
    with open(path, "wb") as f: f.write(png)
except OSError:
    path = "entry.png"
    with open(path, "wb") as f: f.write(png)
print(path, len(png), "bytes")
