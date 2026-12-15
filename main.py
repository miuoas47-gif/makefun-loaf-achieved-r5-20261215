#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Stdlib only. Hand-rolled RGB buffer + PNG encoder (zlib/struct).
Deterministic: no randomness, no time, no external assets.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0:
            a = alpha
            buf[i] = int(buf[i] * (1 - a) + color[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0:
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, width, color, alpha=1.0, a0=0.0, a1=360.0):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= width / 2:
                ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
                if a1 - a0 >= 360:
                    inside = True
                else:
                    lo, hi = a0 % 360, a1 % 360
                    inside = lo <= ang <= hi if lo <= hi else (ang >= lo or ang <= hi)
                if inside:
                    blend(x, y, color, alpha)


def capsule(x0, y0, x1, y1, width, color, alpha=1.0):
    r = width / 2
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= r:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, color, alpha)


def rounded_rect(x0, y0, x1, y1, rad, color, alpha=1.0):
    for y in range(y0, y1):
        for x in range(x0, x1):
            qx = min(max(x, x0 + rad), x1 - rad)
            qy = min(max(y, y0 + rad), y1 - rad)
            if math.hypot(x - qx, y - qy) <= rad or (x0 + rad <= x < x1 - rad) or (y0 + rad <= y < y1 - rad):
                blend(x, y, color, alpha)


# palette
CREAM = (255, 238, 205)
PEACH = (255, 205, 150)
TERRA = (205, 92, 52)
DARK = (74, 42, 32)
TEAL = (38, 132, 130)
TEAL_D = (24, 92, 96)
MUSTARD = (242, 178, 62)
CRUST = (190, 112, 42)
CRUST_D = (140, 72, 28)
CRUMB = (255, 222, 158)
FLOUR = (255, 252, 244)
WHITE = (255, 255, 255)


def flour_cluster(cx, cy, scale=1.0, alpha=0.85):
    """Irregular dusting: overlapping small puffs, not polka dots."""
    for dx, dy, r in [(0, 0, 22), (-24, 8, 15), (24, 6, 16), (-10, -10, 13),
                      (14, -9, 12), (0, 12, 14), (-34, -2, 9), (36, 0, 9)]:
        # wide, flat puffs read as dust; round ones read as popcorn
        ellipse(int(cx + dx * scale), int(cy + dy * scale),
                max(4, int(r * 1.5 * scale)), max(3, int(r * 0.62 * scale)),
                FLOUR, alpha * 0.82)


def background():
    for y in range(H):
        t = y / H
        c = tuple(int(CREAM[i] * (1 - t) + PEACH[i] * t) for i in range(3))
        rect(0, y, W, y + 1, c)
    # warm halo behind hero
    circle(512, 445, 345, (255, 222, 164))
    ring(512, 445, 345, 9, TERRA, 0.45)
    # bunting in top corners
    for side in (0, 1):
        for i in range(5):
            x = 18 + i * 52 if side == 0 else 1006 - i * 52
            y = 14 + i * 20
            col = [TERRA, MUSTARD, TEAL, (232, 122, 90), MUSTARD][i]
            polygon([(x, y), (x + (44 if side == 0 else -44), y + 16),
                     (x + (10 if side == 0 else -10), y + 58)], col, 0.95)
    # left shelf with jars
    rect(28, 392, 218, 410, CRUST_D)
    for jx, jc, jh in [(52, MUSTARD, 78), (112, TERRA, 98), (168, TEAL, 66)]:
        rounded_rect(jx, 392 - jh, jx + 42, 392, 10, jc)
        rect(jx - 3, 392 - jh - 14, jx + 45, 392 - jh, DARK)
        ellipse(jx + 21, 392 - jh // 2, 11, 16, FLOUR, 0.75)
    rect(28, 560, 218, 578, CRUST_D)
    # wheat bundle on lower shelf
    for k in range(-2, 3):
        capsule(112, 560, 112 + k * 18, 468, 7, MUSTARD)
        ellipse(112 + k * 18, 462, 11, 24, (226, 156, 58))
    ellipse(175, 532, 34, 28, CRUST)
    capsule(152, 520, 198, 508, 9, CRUMB)
    # right oven with glowing window
    rounded_rect(812, 420, 992, 700, 26, (146, 84, 62))
    rounded_rect(838, 468, 966, 610, 22, DARK)
    rounded_rect(854, 484, 950, 594, 16, (255, 154, 62))
    ellipse(902, 560, 52, 30, (255, 205, 96))
    ellipse(902, 566, 34, 20, CRUST)
    for kx in (852, 902, 952):
        circle(kx, 444, 13, MUSTARD)
        circle(kx, 444, 6, DARK)
    rect(812, 700, 992, 720, CRUST_D)
    # hanging whisk, top right of oven
    capsule(902, 300, 902, 352, 10, DARK)
    ring(902, 386, 30, 7, TEAL_D)
    ring(902, 386, 17, 6, TEAL_D)
    # floor
    rect(0, 820, W, H, (222, 140, 84))
    rect(0, 820, W, 838, TERRA)
    for x in range(-100, W, 170):
        capsule(x, 1024, x + 90, 838, 6, (196, 108, 62), 0.7)
    ellipse(512, 940, 300, 46, (180, 96, 54), 0.55)  # ground shadow


def loaf(cx, cy):
    """Tall, proudly lopsided dome: huge left shoulder, droopy right ear."""
    ellipse(cx - 55, cy + 38, 228, 105, CRUST_D)          # dark base
    ellipse(cx - 78, cy - 8, 198, 138, CRUST)             # main dome
    ellipse(cx + 142, cy + 42, 112, 82, CRUST)            # droopy ear
    ellipse(cx - 105, cy - 62, 138, 78, (220, 146, 64))   # lit shoulder
    ellipse(cx + 96, cy - 28, 92, 62, (206, 126, 52))
    ellipse(cx - 30, cy + 104, 188, 34, CRUST_D)          # curved underside shade
    ellipse(cx - 30, cy + 92, 170, 26, (164, 92, 38))
    # toasted speckles on the crust
    for sx, sy in [(-210, 30), (-120, 62), (-20, 74), (86, 66), (188, 74),
                   (-238, -28), (214, 22), (-64, -104), (150, -52)]:
        ellipse(cx + sx, cy + sy, 13, 7, CRUST_D, 0.55)
    # flour dusting across the crown
    flour_cluster(cx - 130, cy - 92, 1.15, 0.75)
    flour_cluster(cx + 30, cy - 78, 0.95, 0.65)
    flour_cluster(cx + 150, cy - 8, 0.8, 0.6)
    # bold scoring slashes, opening pale
    for sx, sy, ln in [(-168, -30, 52), (-72, -66, 58), (30, -58, 54), (128, -6, 44)]:
        capsule(cx + sx - ln, cy + sy + 26, cx + sx + ln, cy + sy - 26, 26, CRUMB)
        capsule(cx + sx - ln, cy + sy + 26, cx + sx + ln, cy + sy - 26, 11, FLOUR)
        capsule(cx + sx - ln, cy + sy + 38, cx + sx + ln, cy + sy - 14, 7, CRUST_D, 0.8)


def robot():
    # legs: left planted, right sliding away on flour
    capsule(462, 748, 398, 884, 56, TEAL_D)
    capsule(572, 748, 716, 862, 56, TEAL_D)
    circle(430, 820, 34, TEAL)          # knee joint
    circle(648, 806, 34, TEAL)
    ellipse(368, 916, 84, 32, DARK)     # planted foot
    ellipse(368, 904, 84, 20, (110, 66, 48))
    ellipse(752, 884, 88, 32, DARK)     # sliding foot, toe up
    ellipse(752, 872, 88, 20, (110, 66, 48))
    # arms raised high, mitts reaching the loaf underside
    capsule(392, 612, 300, 408, 54, TEAL_D)
    capsule(300, 408, 318, 300, 50, TEAL_D)
    capsule(632, 612, 724, 424, 54, TEAL_D)
    capsule(724, 424, 706, 322, 50, TEAL_D)
    circle(300, 408, 36, TEAL)          # elbows
    circle(724, 424, 36, TEAL)
    # body, leaning into the slip
    rounded_rect(368, 540, 656, 798, 72, TEAL)
    ellipse(512, 556, 128, 22, (66, 160, 156), 0.8)   # shoulder light
    # baker's apron
    polygon([(428, 592), (596, 592), (622, 786), (402, 786)], (255, 246, 226))
    rect(428, 592, 596, 618, TERRA)               # apron strap band
    rounded_rect(458, 684, 566, 766, 14, (232, 196, 150))  # pocket outline
    rounded_rect(464, 690, 560, 760, 12, (255, 230, 196))
    rect(464, 690, 560, 706, MUSTARD)             # pocket trim
    ellipse(512, 736, 30, 18, CRUST)              # tiny loaf stitched on pocket
    capsule(494, 730, 530, 722, 7, CRUMB)
    flour_cluster(512, 660, 0.9, 0.8)             # floury handprint smudge
    circle(512, 640, 13, TERRA)                   # apron button heart-dot
    # ear dials (neck is tucked behind the head/body join)
    circle(348, 438, 34, MUSTARD)
    circle(676, 438, 34, MUSTARD)
    circle(348, 438, 16, TERRA)
    circle(676, 438, 16, TERRA)
    # head
    rounded_rect(352, 306, 672, 552, 88, TEAL)
    rounded_rect(386, 338, 638, 522, 66, (255, 243, 214))
    # one big expressive eye, pupil up at the loaf
    circle(512, 414, 82, WHITE)
    ring(512, 414, 82, 13, DARK)
    circle(500, 388, 39, DARK)
    circle(515, 373, 14, WHITE)
    circle(485, 404, 7, WHITE)
    # delighted open mouth with tongue, clear of the eye
    ellipse(512, 514, 40, 24, DARK)
    ellipse(512, 525, 25, 12, (238, 120, 110))
    ellipse(512, 500, 42, 14, (255, 243, 214))
    ellipse(414, 484, 36, 21, (255, 150, 120), 0.85)
    ellipse(610, 484, 36, 21, (255, 150, 120), 0.85)
    # flour dusting: crown, cheek, shoulder, apron edge
    flour_cluster(408, 330, 1.0, 0.9)
    flour_cluster(622, 352, 0.85, 0.85)
    flour_cluster(402, 586, 0.9, 0.8)
    flour_cluster(624, 742, 1.0, 0.8)
    flour_cluster(448, 786, 0.8, 0.75)


def mitts():
    """Oven mitts gripping the loaf, drawn over its underside."""
    for mx, my, thumb in [(318, 292, -1), (706, 314, 1)]:
        ellipse(mx, my, 54, 46, MUSTARD)
        ellipse(mx, my - 18, 40, 26, (255, 205, 96))
        for fx in (-30, -10, 12, 32):   # finger bumps over crust
            circle(mx + fx, my - 38, 15, MUSTARD)
            capsule(mx + fx, my - 46, mx + fx, my - 24, 5, (196, 128, 34), 0.8)
        circle(mx + thumb * 52, my - 4, 20, MUSTARD)      # thumb
        capsule(mx + thumb * 40, my - 16, mx + thumb * 58, my + 8, 5,
                (196, 128, 34), 0.8)
        rounded_rect(mx - 50, my + 28, mx + 50, my + 50, 9, TERRA)  # cuff
        capsule(mx - 38, my + 39, mx + 38, my + 39, 5, FLOUR, 0.85)
        flour_cluster(mx, my - 6, 0.6, 0.65)


def steam_and_sparkles():
    """Fresh-from-the-oven steam curls and celebration sparkles."""
    for sx, sy in [(392, 66), (512, 44), (636, 70)]:
        ring(sx, sy, 26, 11, FLOUR, 0.9, 90, 300)
        ring(sx + 8, sy - 30, 17, 9, FLOUR, 0.75, 270, 130)
    for sx, sy, r, col in [(196, 150, 30, MUSTARD), (842, 168, 34, TERRA),
                           (262, 252, 20, TERRA), (782, 262, 22, MUSTARD),
                           (96, 238, 18, MUSTARD), (884, 330, 18, TEAL)]:
        polygon([(sx, sy - r), (sx + r // 4, sy - r // 4), (sx + r, sy),
                 (sx + r // 4, sy + r // 4), (sx, sy + r),
                 (sx - r // 4, sy + r // 4), (sx - r, sy),
                 (sx - r // 4, sy - r // 4)], col, 0.95)


def feet_over_cloud():
    """Shins + toe caps poke through the flour cloud so the slip reads."""
    capsule(428, 824, 382, 892, 50, TEAL_D)
    capsule(650, 810, 728, 862, 50, TEAL_D)
    ellipse(352, 908, 76, 28, DARK)
    ellipse(352, 898, 76, 17, (110, 66, 48))
    ellipse(756, 876, 80, 28, DARK)
    ellipse(756, 866, 80, 17, (110, 66, 48))
    flour_cluster(330, 892, 0.7, 0.8)
    flour_cluster(790, 860, 0.7, 0.8)


def flour_clouds():
    # big comedic cloud burst around the sliding foot
    for (x, y, r) in [(238, 912, 58), (322, 942, 70), (660, 936, 64),
                      (772, 912, 82), (862, 946, 56), (158, 950, 46),
                      (830, 862, 44), (905, 902, 38)]:
        circle(x, y, r, FLOUR, 0.94)
    ellipse(500, 962, 320, 40, FLOUR, 0.8)
    # spray droplets kicked up by the slip
    for (x, y, r) in [(848, 800, 13), (896, 838, 10), (812, 764, 9),
                      (930, 790, 8), (782, 724, 7), (210, 842, 10),
                      (168, 884, 8), (252, 800, 7)]:
        circle(x, y, r, FLOUR, 0.95)
    # motion arcs trailing the sliding foot
    ring(752, 884, 128, 10, FLOUR, 0.85, 300, 30)
    ring(752, 884, 168, 9, FLOUR, 0.6, 305, 15)


def draw():
    background()
    steam_and_sparkles()
    robot()
    loaf(512, 205)
    mitts()
    flour_clouds()
    feet_over_cloud()


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
