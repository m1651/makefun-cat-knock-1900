#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Draws one 1024x1024 PNG with nothing but the Python standard library:
a small scanline rasterizer (polygons, ellipses, capsules) rendered at
2x and box-downsampled for anti-aliasing, then a hand-rolled PNG writer.
No network, no files read, no third-party packages.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
SIZE = 1024
W = SIZE * S
buf = bytearray(W * W * 3)


# ---------------------------------------------------------------- rasterizer
def _span(y, x0, x1, color):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def poly(points, color):
    """Scanline-fill a polygon given in 1024-space coordinates."""
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def capsule(x1, y1, x2, y2, width, color):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, width / 2, color)
    circle(x2, y2, width / 2, color)


def stroke(points, width, color):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        capsule(x1, y1, x2, y2, width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    steps = max(8, int(abs(a1 - a0) * 24))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    stroke(pts, width, color)


def blob(cx, cy, rx, ry, color, wobble):
    """Irregular puddle outline: radial multipliers, cosine-smoothed."""
    pts = []
    n = len(wobble)
    for i in range(96):
        t = i / 96 * n
        k = int(t) % n
        frac = t - int(t)
        ease = (1 - math.cos(frac * math.pi)) / 2
        m = wobble[k] * (1 - ease) + wobble[(k + 1) % n] * ease
        a = 2 * math.pi * i / 96
        pts.append((cx + rx * m * math.cos(a), cy + ry * m * math.sin(a)))
    poly(pts, color)


def rrect(cx, cy, w, h, r, color, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for ccx, ccy, a0 in ((w/2-r, -h/2+r, -math.pi/2), (w/2-r, h/2-r, 0),
                         (-w/2+r, h/2-r, math.pi/2), (-w/2+r, -h/2+r, math.pi)):
        for i in range(9):
            a = a0 + (math.pi / 2) * i / 8
            ex, ey = ccx + r * math.cos(a), ccy + r * math.sin(a)
            pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color)


def vgradient(y0, y1, top, bottom):
    for y in range(int(y0 * S), int(y1 * S)):
        t = (y / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        _span(y, 0, W - 1, c)


# ------------------------------------------------------------------- palette
WALL_T, WALL_B = (250, 226, 190), (243, 200, 152)
TEAL, TEAL_D = (38, 128, 128), (27, 96, 100)
WOOD, WOOD_D, WOOD_L = (166, 106, 62), (128, 78, 44), (196, 138, 86)
ORANGE, ORANGE_D, ORANGE_L = (244, 150, 62), (214, 112, 38), (252, 183, 106)
CREAM, PINK, PINK_D = (255, 240, 214), (248, 150, 160), (226, 106, 122)
COFFEE, COFFEE_D, COFFEE_L = (92, 52, 30), (62, 34, 20), (140, 92, 58)
INK = (58, 40, 34)
WHITE = (255, 252, 246)
GOLD = (250, 196, 64)
GREEN = (64, 150, 92)


def paw_print(cx, cy, scale, rot, color):
    cr, sr = math.cos(rot), math.sin(rot)

    def place(dx, dy):
        return (cx + (dx * cr - dy * sr) * scale,
                cy + (dx * sr + dy * cr) * scale)
    x, y = place(0, 6)
    ellipse(x, y, 13 * scale, 10 * scale, color, rot)
    for dx, dy in ((-15, -6), (-5, -12), (5, -12), (15, -6)):
        x, y = place(dx, dy)
        ellipse(x, y, 5.5 * scale, 7.5 * scale, color, rot)


# stroke-font letters, unit box, y down
LETTERS = {
    'W': [[(0, 0), (0.18, 1), (0.38, 0.25), (0.58, 1), (0.78, 0)]],
    'H': [[(0, 0), (0, 1)], [(0.7, 0), (0.7, 1)], [(0, 0.5), (0.7, 0.5)]],
    'O': [[(0.35, 0), (0.65, 0.12), (0.72, 0.5), (0.65, 0.88), (0.35, 1),
           (0.05, 0.88), (0, 0.5), (0.05, 0.12), (0.35, 0)]],
    'M': [[(0, 1), (0, 0), (0.38, 0.55), (0.76, 0), (0.76, 1)]],
    'E': [[(0.68, 0), (0, 0), (0, 1), (0.68, 1)], [(0, 0.5), (0.55, 0.5)]],
    ',': [[(0.15, 0.78), (0.05, 1.05)]],
    '?': [[(0.05, 0.18), (0.3, 0), (0.6, 0.08), (0.66, 0.32), (0.38, 0.55),
           (0.38, 0.72)], [(0.38, 0.97), (0.39, 0.98)]],
    ' ': [],
}


def text(s, x, y, size, color, width=11):
    for ch in s:
        if ch == ' ':
            x += size * 0.45
            continue
        for line in LETTERS[ch]:
            stroke([(x + px * size, y + py * size) for px, py in line],
                   width, color)
        x += size * 0.92


# --------------------------------------------------------------------- scene
def draw():
    # wall and wainscot
    vgradient(0, 660, WALL_T, WALL_B)
    poly([(0, 560), (1024, 560), (1024, 660), (0, 660)], TEAL)
    poly([(0, 548), (1024, 548), (1024, 566), (0, 566)], TEAL_D)
    for x in range(40, 1024, 128):
        capsule(x, 580, x, 645, 5, TEAL_D)

    # crooked picture frame on the wall (someone bumped it, surely not the cat)
    rrect(150, 150, 210, 160, 10, WOOD_D, rot=-0.14)
    rrect(150, 150, 178, 128, 6, (214, 236, 232), rot=-0.14)
    ellipse(112, 122, 26, 26, GOLD, rot=-0.14)
    poly([(70, 196), (140, 128), (190, 178), (222, 146), (238, 200)], TEAL)

    # window light, top right
    rrect(862, 158, 250, 270, 14, WHITE)
    rrect(862, 158, 218, 238, 8, (196, 228, 238))
    capsule(862, 44, 862, 272, 10, WHITE)
    capsule(756, 158, 968, 158, 10, WHITE)

    # tabletop
    poly([(0, 660), (1024, 660), (1024, 1024), (0, 1024)], WOOD)
    poly([(0, 660), (1024, 660), (1024, 700), (0, 700)], WOOD_L)
    for y, wdt in ((760, 6), (848, 7), (944, 8)):
        capsule(-10, y, 1034, y - 14, wdt, WOOD_D)
    for x, y in ((120, 800), (420, 905), (880, 985), (60, 965)):
        arc(x, y, 46, 12, 0.15, math.pi - 0.15, 5, WOOD_D)

    # soft shadows
    ellipse(390, 918, 270, 46, WOOD_D)
    ellipse(770, 872, 220, 40, WOOD_D)

    # coffee spill: big glossy puddle reaching toward the viewer
    blob(748, 902, 300, 84, COFFEE_D,
         [1.0, 0.92, 1.05, 0.95, 1.1, 0.9, 1.02, 0.88, 1.06, 0.94, 1.0, 0.9])
    blob(742, 896, 264, 68, COFFEE,
         [1.0, 0.94, 1.04, 0.96, 1.08, 0.92, 1.0, 0.9, 1.05, 0.95, 1.0, 0.92])
    # empty coffee-ring stain where the mug used to sit, safely out of reach
    arc(128, 716, 56, 19, 0, 2 * math.pi, 7, COFFEE_L)
    arc(660, 862, 120, 30, 2.9, 5.6, 9, COFFEE_L)
    arc(838, 934, 90, 22, 0.4, 2.6, 8, COFFEE_L)
    for x, y, r in ((468, 856, 13), (430, 902, 9), (990, 812, 11),
                    (952, 770, 7), (560, 968, 10), (1010, 880, 8)):
        circle(x, y, r, COFFEE)

    # paw prints in the spill, marching straight back to the cat
    paw_print(892, 924, 1.05, -0.6, (176, 126, 84))
    paw_print(798, 948, 0.98, -1.0, (176, 126, 84))
    paw_print(704, 936, 0.9, -0.5, (176, 126, 84))

    # ---- cat body, sitting upright and very, very calm
    ellipse(392, 712, 218, 232, ORANGE)                    # torso
    ellipse(214, 838, 104, 92, ORANGE, rot=0.35)           # haunches
    ellipse(566, 838, 104, 92, ORANGE, rot=-0.35)
    ellipse(392, 736, 128, 192, CREAM)                     # chest bib
    for x, y, rot in ((228, 640, 0.5), (216, 726, 0.3), (556, 640, -0.5),
                      (568, 726, -0.3), (262, 566, 0.7), (522, 566, -0.7)):
        ellipse(x, y, 44, 15, ORANGE_D, rot=rot)           # tabby stripes

    ellipse(478, 900, 96, 52, ORANGE)                      # belly-to-tail fill
    # tail wrapped around the front, tip just touching the spill's edge
    stroke([(196, 862), (268, 928), (420, 956), (566, 944), (648, 916)],
           50, ORANGE)
    for x, y in ((300, 934), (408, 952), (512, 950)):
        capsule(x, y - 15, x + 8, y + 15, 14, ORANGE_D)
    ellipse(656, 912, 36, 27, ORANGE_L, rot=-0.45)
    ellipse(672, 904, 20, 13, COFFEE, rot=-0.45)

    # front legs: left planted, right raised to the chest in protest
    capsule(318, 760, 312, 896, 62, ORANGE)
    capsule(338, 786, 334, 884, 10, ORANGE_D)
    ellipse(310, 908, 52, 30, ORANGE_L)
    for dx in (-26, 0, 26):
        capsule(310 + dx, 892, 310 + dx, 916, 6, ORANGE_D)
    capsule(486, 736, 452, 640, 58, ORANGE)
    ellipse(446, 622, 46, 40, ORANGE_L, rot=-0.4)          # raised paw
    for dx, dy in ((-24, -14), (0, -22), (24, -14)):
        ellipse(446 + dx, 622 + dy, 10, 13, PINK)
    ellipse(446, 634, 17, 13, PINK)
    # one guilty coffee drip falling from that paw
    ellipse(446, 700, 10, 17, COFFEE)
    circle(446, 736, 7, COFFEE)

    # ---- head
    poly([(238, 300), (268, 118), (392, 218)], ORANGE)     # ears
    poly([(546, 300), (516, 118), (392, 218)], ORANGE)
    poly([(272, 272), (290, 168), (356, 226)], PINK)
    poly([(512, 272), (494, 168), (428, 226)], PINK)
    ellipse(392, 372, 208, 182, ORANGE)
    arc(392, 372, 202, 176, math.pi * 0.62, math.pi * 1.18, 10, ORANGE_L)
    for x, rot in ((322, -0.25), (392, 0.0), (462, 0.25)):  # forehead stripes
        capsule(x, 216, x + rot * 44, 254, 16, ORANGE_D)
    for x, y, rot in ((214, 392, 0.25), (570, 392, -0.25),
                      (226, 452, -0.15), (558, 452, 0.15)):
        ellipse(x, y, 42, 13, ORANGE_D, rot=rot)           # cheek stripes

    # muzzle
    ellipse(392, 478, 104, 66, CREAM)
    ellipse(318, 512, 34, 19, (252, 196, 178))             # blush
    ellipse(466, 512, 34, 19, (252, 196, 178))

    # huge innocent eyes, darting up and away from the mug (to the left)
    for cx in (308, 476):
        ellipse(cx, 384, 56, 66, WHITE)
        ellipse(cx, 384, 56, 66, WHITE)
        circle(cx - 20, 362, 30, GREEN)
        ellipse(cx - 22, 362, 13, 24, INK)
        circle(cx - 30, 348, 9, WHITE)
        circle(cx - 8, 378, 5, WHITE)
        arc(cx, 384, 58, 68, math.pi * 1.08, math.pi * 1.92, 9, INK)
    # raised brows: pure surprise, your honour
    arc(308, 300, 52, 26, math.pi * 1.12, math.pi * 1.88, 11, ORANGE_D)
    arc(476, 300, 52, 26, math.pi * 1.12, math.pi * 1.88, 11, ORANGE_D)

    # nose and small round "o" mouth
    poly([(372, 452), (412, 452), (392, 476)], PINK_D)
    ellipse(392, 508, 17, 21, INK)
    ellipse(392, 514, 9, 11, (150, 70, 80))
    # whiskers, perfectly still
    for x1, y1, x2, y2 in ((300, 462, 168, 438), (298, 486, 172, 492),
                           (302, 508, 196, 544), (484, 462, 616, 438),
                           (486, 486, 612, 492), (482, 508, 588, 544)):
        capsule(x1, y1, x2, y2, 6, WHITE)

    # crooked halo, slipping off one ear
    arc(392, 104, 104, 30, 0, 2 * math.pi, 15, GOLD, rot=-0.16)
    arc(392, 104, 104, 30, 0.3, 2.4, 6, (255, 226, 140), rot=-0.16)
    for x, y in ((128, 330), (652, 352), (96, 468)):
        capsule(x - 16, y, x + 16, y, 7, GOLD)
        capsule(x, y - 16, x, y + 16, 7, GOLD)

    # ---- the mug, on its side, still steaming
    # handle first, poking up behind the body
    arc(884, 668, 62, 74, -1.9, 1.5, 30, TEAL_D)
    # body: a fat cylinder lying down, mouth toward the cat
    poly([(648, 648), (872, 612), (896, 806), (660, 848)], TEAL)
    ellipse(884, 709, 34, 98, TEAL_D, rot=0.06)            # base end
    poly([(648, 648), (872, 612), (880, 668), (654, 706)], (84, 170, 168))
    poly([(700, 642), (760, 634), (772, 838), (706, 844)], WHITE)  # stripe
    ellipse(736, 742, 30, 44, GOLD)                        # medallion
    paw_print(736, 742, 1.5, 0.0, TEAL_D)
    # open mouth of the mug, coffee still inside the rim
    ellipse(652, 748, 52, 102, WHITE, rot=0.05)
    ellipse(650, 748, 40, 88, COFFEE_D, rot=0.05)
    ellipse(646, 724, 26, 52, COFFEE, rot=0.05)
    arc(652, 748, 52, 102, -1.2, 1.2, 8, (210, 220, 216), rot=0.05)
    # last of the coffee pouring out onto the table
    poly([(630, 802), (656, 808), (674, 882), (620, 882)], COFFEE)
    ellipse(648, 886, 44, 13, COFFEE)
    # splash droplets flying off the rim
    for x, y, r in ((596, 668, 10), (566, 716, 7), (604, 612, 8),
                    (540, 664, 6), (918, 596, 8), (946, 648, 6)):
        circle(x, y, r, COFFEE)

    # steam curls over mug and spill
    for x, y, ph in ((736, 566, 0.0), (838, 548, 1.4)):
        pts = [(x + 22 * math.sin(ph + t * 2.6), y - t * 96)
               for t in (i / 16 for i in range(17))]
        stroke(pts, 11, (255, 248, 236))

    # speech bubble: the defence rests
    poly([(604, 186), (552, 306), (684, 202)], WHITE)
    rrect(772, 150, 452, 140, 62, (226, 206, 182))
    rrect(772, 150, 438, 126, 56, WHITE)
    text("WHO, ME?", 600, 116, 56, INK, width=11)


# ------------------------------------------------------------------ PNG out
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        size = write_png(path, pixels)
    print(f"wrote {path} {SIZE}x{SIZE} {size} bytes")


if __name__ == "__main__":
    main()
