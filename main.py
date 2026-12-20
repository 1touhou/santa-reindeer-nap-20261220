#!/usr/bin/env python3
"""Wordless Christmas Eve picture: Santa's reindeer caught napping.

Pure Python 3 standard library only. A small supersampling rasterizer
(2x, box-downsampled) draws a 1024x1024 scene and writes entry.png to
$OUTPUT_DIR (or /output). Deterministic: fixed seed, no clock, no fonts.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
S = 2
IW, IH = W * S, H * S
buf = bytearray(IW * IH * 3)


def blend(x, y, col, a=1.0):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        elif a > 0.0:
            b = 1.0 - a
            buf[i] = int(buf[i] * b + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * b + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * b + col[2] * a)


def mix(c1, c2, t):
    return tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def vgrad(y0, y1, top, bot):
    for yy in range(int(y0 * S), int(y1 * S)):
        t = min(1.0, max(0.0, (yy / S - y0) / max(1.0, y1 - y0)))
        col = mix(top, bot, t)
        buf[yy * IW * 3:(yy + 1) * IW * 3] = bytes(col) * IW


def span(yy, x0, x1, col, a=1.0):
    x0 = max(0, x0)
    x1 = min(IW - 1, x1)
    if x1 < x0 or not (0 <= yy < IH):
        return
    if a >= 1.0:
        i = (yy * IW + x0) * 3
        buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        for xx in range(x0, x1 + 1):
            blend(xx, yy, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = yy / S - cy
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            span(yy, int((cx - dx) * S), int((cx + dx) * S), col, a)
        return
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry) + 2
    for yy in range(int((cy - ext) * S), int((cy + ext) * S) + 1):
        dy = yy / S - cy
        for xx in range(int((cx - ext) * S), int((cx + ext) * S) + 1):
            dx = xx / S - cx
            u = dx * cr + dy * sr
            v = -dx * sr + dy * cr
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                blend(xx, yy, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def polygon(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, int(nodes[i] * S), int(nodes[i + 1] * S), col, a)


def thick_line(x1, y1, x2, y2, w, col, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, a)


def polyline(pts, w, col, a=1.0):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   w, col, a)


def bezier(p0, p1, p2, w, col, a=1.0):
    prev = p0
    for i in range(1, 81):
        t = i / 80
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        thick_line(prev[0], prev[1], x, y, w, col, a)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, w, col, a=1.0):
    steps = max(4, int(abs(a1 - a0) * r))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], w, col, a)
        prev = p



# palette
NAVY = (16, 24, 58)
TEAL = (38, 74, 104)
MOON = (250, 240, 205)
SNOW = (232, 240, 250)
SNOW_SH = (178, 198, 228)
PINE = (18, 52, 54)
PINE_L = (30, 78, 72)
BROWN = (146, 96, 58)
BROWN_D = (110, 68, 40)
CREAM = (238, 214, 178)
RED = (196, 38, 44)
RED_D = (150, 26, 34)
GOLD = (240, 186, 72)
DARK = (40, 28, 24)
GREEN = (52, 128, 74)


def pine(x, base, h, col):
    w = h * 0.34
    polygon([(x - 7, base), (x + 7, base), (x + 5, base - h * 0.16),
              (x - 5, base - h * 0.16)], (74, 48, 32))
    for i, (fy, fw) in enumerate([(0.10, 1.0), (0.38, 0.74), (0.64, 0.46)]):
        yb = base - h * fy
        yt = base - h * (fy + 0.42)
        polygon([(x - w * fw, yb), (x + w * fw, yb), (x, yt)], col)
    ellipse(x, base - h * 0.10, w * 0.72, 7, SNOW, 0.55)


def sky_and_ground(rng):
    vgrad(0, 700, NAVY, TEAL)
    # stars
    for _ in range(240):
        x, y = rng.uniform(0, W), rng.uniform(0, 560)
        r = rng.choice([1.2, 1.6, 2.2, 3.0])
        circle(x, y, r, (255, 252, 235), rng.uniform(0.35, 0.95))
    # moon with halo, top left
    for r, a in [(150, 0.10), (118, 0.14), (94, 0.18)]:
        circle(168, 158, r, MOON, a)
    circle(168, 158, 74, MOON)
    circle(140, 132, 13, (232, 218, 182))
    circle(196, 184, 10, (232, 218, 182))
    circle(178, 118, 8, (236, 224, 192))
    # distant hills
    ellipse(120, 760, 520, 210, (52, 84, 122))
    ellipse(920, 780, 560, 230, (44, 76, 114))
    ellipse(520, 820, 640, 220, (70, 104, 142))
    # pine silhouettes on the hills
    for x, b, h in [(60, 640, 190), (128, 668, 150), (952, 650, 200),
                    (1000, 690, 150), (884, 682, 128), (196, 690, 110)]:
        pine(x, b, h, PINE)
    # snow field
    vgrad(700, H, (214, 228, 246), SNOW)
    ellipse(512, 1010, 760, 300, SNOW)
    ellipse(180, 880, 340, 90, (240, 246, 253))
    ellipse(880, 900, 330, 96, (238, 244, 252))
    # sparkle in the snow
    for _ in range(160):
        x, y = rng.uniform(0, W), rng.uniform(720, 1010)
        circle(x, y, rng.choice([1.2, 1.8]), (255, 255, 255),
               rng.uniform(0.3, 0.8))



def sleigh():
    # soft shadow
    ellipse(806, 852, 196, 30, SNOW_SH, 0.65)
    # runners
    bezier((648, 838), (800, 862), (962, 830), 11, GOLD)
    bezier((962, 830), (992, 812), (986, 778), 11, GOLD)
    thick_line(706, 800, 700, 842, 10, GOLD)
    thick_line(902, 796, 912, 838, 10, GOLD)
    # body: curved red hull
    polygon([(652, 716), (700, 782), (790, 806), (900, 800), (958, 748),
              (968, 690), (920, 700), (700, 700)], RED)
    polygon([(652, 716), (700, 782), (790, 806), (900, 800), (958, 748),
              (950, 762), (892, 812), (786, 818), (694, 792), (646, 728)],
            RED_D)
    # gold trim along the top edge
    bezier((652, 712), (806, 688), (966, 688), 9, GOLD)
    circle(966, 688, 13, GOLD)
    # seat back
    polygon([(896, 700), (958, 688), (962, 612), (916, 600), (892, 640)],
            RED_D)
    bezier((916, 602), (940, 598), (960, 612), 8, GOLD)
    # gift sack bulging behind the seat
    ellipse(838, 636, 96, 82, GREEN)
    ellipse(806, 600, 62, 52, (64, 148, 88))
    polygon([(884, 576), (916, 540), (930, 584), (900, 606)], GREEN)
    thick_line(884, 580, 902, 604, 9, GOLD)
    # gift boxes poking out
    polygon([(742, 618), (806, 618), (806, 668), (742, 668)], (84, 110, 196))
    thick_line(774, 618, 774, 668, 9, GOLD)
    thick_line(742, 643, 806, 643, 9, GOLD)
    polygon([(688, 648), (742, 648), (742, 694), (688, 694)], (196, 120, 52))
    thick_line(715, 648, 715, 694, 8, RED)
    # lantern hanging at the front, warm glow
    for r, a in [(66, 0.10), (46, 0.16)]:
        circle(646, 736, r, (255, 196, 96), a)
    thick_line(646, 700, 646, 716, 6, DARK)
    polygon([(628, 716), (664, 716), (658, 762), (634, 762)], DARK)
    ellipse(646, 739, 13, 17, (255, 214, 120))


def antler(x, y, flip, col):
    main = [(x, y), (x + flip * 26, y - 62), (x + flip * 58, y - 118),
            (x + flip * 96, y - 152)]
    polyline(main, 13, col)
    polyline([(x + flip * 20, y - 48), (x + flip * 2, y - 96),
              (x + flip * 10, y - 132)], 10, col)
    polyline([(x + flip * 48, y - 102), (x + flip * 40, y - 152),
              (x + flip * 54, y - 186)], 10, col)
    polyline([(x + flip * 80, y - 138), (x + flip * 104, y - 176)], 9, col)


def reindeer():
    # ground shadow
    ellipse(448, 848, 300, 42, SNOW_SH, 0.7)
    # tail
    ellipse(664, 612, 34, 58, CREAM, 1.0, 0.5)
    # folded hind leg + hoof
    ellipse(592, 768, 118, 52, BROWN_D, 1.0, -0.12)
    ellipse(688, 792, 40, 24, DARK, 1.0, -0.2)
    # body, curled up asleep
    ellipse(462, 672, 238, 138, BROWN, 1.0, -0.06)
    ellipse(470, 716, 196, 96, mix(BROWN, CREAM, 0.35), 1.0, -0.05)
    # spots on the flank
    for x, y, r in [(540, 612, 15), (592, 646, 12), (498, 584, 11),
                    (620, 600, 10)]:
        ellipse(x, y, r, r * 0.7, CREAM, 0.75, -0.3)
    # front legs stretched out as a pillow
    ellipse(300, 800, 132, 40, BROWN_D, 1.0, 0.05)
    ellipse(186, 806, 42, 25, DARK)
    ellipse(330, 762, 116, 36, BROWN, 1.0, 0.04)
    ellipse(226, 766, 38, 23, DARK)
    # neck and head resting on the legs
    ellipse(322, 690, 92, 74, BROWN, 1.0, 0.55)
    ellipse(272, 716, 96, 68, BROWN, 1.0, 0.18)
    # muzzle
    ellipse(196, 748, 56, 40, CREAM, 1.0, 0.15)
    # dimmed red nose, glowing faintly
    for r, a in [(44, 0.12), (30, 0.18)]:
        circle(152, 740, r, (255, 90, 80), a)
    circle(152, 740, 19, (214, 44, 48))
    circle(145, 732, 6, (255, 170, 160))
    # closed eye: a peaceful downward arc, plus lashes
    arc(262, 700, 26, math.radians(15), math.radians(165), 7, DARK)
    thick_line(240, 716, 232, 728, 5, DARK)
    thick_line(262, 726, 260, 740, 5, DARK)
    # rosy cheek
    ellipse(300, 742, 24, 15, (232, 140, 120), 0.55)
    # ear flopped sideways
    ellipse(348, 648, 52, 22, BROWN_D, 1.0, -0.55)
    ellipse(350, 650, 34, 12, (222, 168, 140), 1.0, -0.55)
    # antlers
    antler(330, 640, 1, (196, 158, 110))
    antler(286, 648, -1, (178, 140, 96))
    # Santa hat slipped over the near antler
    polygon([(352, 566), (428, 512), (446, 560), (384, 606)], RED)
    ellipse(392, 592, 52, 17, (250, 250, 248), 1.0, -0.5)
    circle(438, 528, 21, (250, 250, 248))



def harness():
    # one strap still on, across the chest, bells attached
    bezier((356, 596), (420, 700), (452, 806), 30, RED)
    bezier((356, 596), (420, 700), (452, 806), 30, RED)
    for x, y in [(382, 648), (406, 712), (430, 772)]:
        circle(x, y, 17, GOLD)
        circle(x - 5, y - 5, 5, (255, 232, 170))
        thick_line(x - 9, y + 8, x + 9, y + 8, 4, (150, 104, 30))
    # the other strap has slipped off and trails in the snow
    bezier((470, 800), (560, 858), (668, 838), 24, RED_D)
    bezier((668, 838), (716, 826), (724, 788), 20, RED)
    for x, y in [(548, 848), (626, 842), (700, 818)]:
        circle(x, y, 15, GOLD)
        circle(x - 4, y - 4, 4, (255, 232, 170))
    # one rein still runs to the sleigh, sagging slack
    bezier((452, 640), (580, 720), (664, 716), 7, (120, 74, 44))
    # the loose rein end coiled in the snow by the nose
    arc(120, 838, 44, 0, math.radians(330), 8, (120, 74, 44))
    arc(120, 838, 27, math.radians(40), math.radians(380), 8,
        (140, 88, 54))
    # tipped-over empty mug: the coffee did not help
    polygon([(84, 884), (140, 884), (132, 928), (92, 928)], (84, 110, 196))
    arc(146, 906, 17, math.radians(-80), math.radians(80), 8,
        (84, 110, 196))
    ellipse(112, 884, 28, 8, (70, 44, 30))
    ellipse(168, 936, 44, 10, (110, 72, 48), 0.7)


def sleep_bubbles():
    # translucent bubbles drifting up from the nose (no letters, just sleep)
    for x, y, r in [(128, 688, 13), (104, 640, 19), (122, 578, 27),
                    (96, 502, 37)]:
        circle(x, y, r, (210, 232, 255), 0.30)
        arc(x, y, r - 3, math.radians(120), math.radians(250), 4,
            (240, 248, 255), 0.8)
    # a tiny crescent moon inside the biggest bubble: dreaming of night
    circle(96, 502, 17, MOON, 0.85)
    circle(106, 496, 15, (120, 150, 190), 0.55)


def snowfall(rng):
    for _ in range(340):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        circle(x, y, rng.choice([2.0, 2.8, 3.8, 5.0]), (255, 255, 255),
               rng.uniform(0.35, 0.9))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * IW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    # read back and verify the signature and size we just wrote
    with open(path, "rb") as f:
        head = f.read(8)
    if head != b"\x89PNG\r\n\x1a\n" or os.path.getsize(path) != len(png):
        raise RuntimeError("entry.png failed read-back verification")


def main():
    rng = random.Random(20261224)
    sky_and_ground(rng)
    sleigh()
    reindeer()
    harness()
    sleep_bubbles()
    snowfall(rng)
    out_dir = os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
