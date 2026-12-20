#!/usr/bin/env python3
"""Wordless comic scene: the world's worst guard dog helps a raccoon raid snacks.

Pure standard library. Draws into an RGB pixel buffer and writes a PNG
to /output/entry.png. No text is drawn anywhere in the image.
"""

import math
import os
import struct
import zlib

W, H = 1200, 900
OUT = "/output/entry.png"

# Palette
INK = (74, 48, 36)
WALL = (250, 238, 205)
TILE = (232, 214, 172)
FLOOR = (196, 140, 96)
FLOOR_LINE = (172, 118, 78)
COUNTER_TOP = (146, 96, 62)
CABINET = (94, 143, 138)
CABINET_DARK = (74, 118, 113)
DOG = (232, 170, 92)
DOG_LIGHT = (250, 219, 168)
DOG_DARK = (196, 126, 58)
EAR = (150, 92, 48)
COLLAR = (214, 64, 64)
TONGUE = (244, 120, 140)
NOSE = (60, 42, 38)
RACCOON = (138, 146, 158)
RACCOON_LIGHT = (214, 218, 224)
RACCOON_DARK = (72, 78, 92)
COOKIE = (214, 154, 82)
COOKIE_DARK = (146, 92, 44)
JAR = (190, 224, 232)
JAR_LID = (214, 64, 64)
HEART = (238, 92, 116)
SPARK = (250, 196, 64)
WHITE = (255, 252, 244)
CHEEK = (250, 170, 150)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h - 1, int(y1))
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self.rect(cx - half, y, cx + half, y, color)

    def ellipse_outline(self, cx, cy, rx, ry, color, thick=6):
        self.ellipse(cx, cy, rx, ry, color)
        self.ellipse(cx, cy, max(1, rx - thick), max(1, ry - thick), WALL)

    def ring(self, cx, cy, rx, ry, color, thick=6, inner=None):
        # Outline by painting outer ellipse, then inner ellipse in `inner`.
        self.ellipse(cx, cy, rx, ry, color)
        if inner is not None:
            self.ellipse(cx, cy, max(1, rx - thick), max(1, ry - thick), inner)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def line(self, x0, y0, x1, y1, color, thick=8):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        r = thick / 2
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1], y, color)

    def arc(self, cx, cy, rx, ry, a0, a1, color, thick=7):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], color, thick)
            prev = p

    def heart(self, cx, cy, s, color):
        self.circle(cx - s * 0.45, cy - s * 0.25, s * 0.52, color)
        self.circle(cx + s * 0.45, cy - s * 0.25, s * 0.52, color)
        self.poly([(cx - s * 0.92, cy - s * 0.05),
                   (cx + s * 0.92, cy - s * 0.05),
                   (cx, cy + s * 1.05)], color)

    def sparkle(self, cx, cy, s, color):
        self.poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22),
                   (cx + s, cy), (cx + s * 0.22, cy + s * 0.22),
                   (cx, cy + s), (cx - s * 0.22, cy + s * 0.22),
                   (cx - s, cy), (cx - s * 0.22, cy - s * 0.22)], color)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)


def cookie(c, cx, cy, r):
    c.circle(cx, cy, r + 4, INK)
    c.circle(cx, cy, r, COOKIE)
    for dx, dy in [(-0.4, -0.3), (0.25, -0.45), (0.45, 0.2),
                   (-0.15, 0.35), (-0.55, 0.25), (0.05, 0.0)]:
        c.circle(cx + dx * r, cy + dy * r, max(3, r * 0.14), COOKIE_DARK)


def jar(c, cx, top, w, h, fill):
    # Glass jar with snacks inside and a lid.
    c.rect(cx - w // 2 - 5, top - 5, cx + w // 2 + 5, top + h + 5, INK)
    c.rect(cx - w // 2, top, cx + w // 2, top + h, JAR)
    c.rect(cx - w // 2 + 8, top + h - fill, cx + w // 2 - 8, top + h - 8, COOKIE)
    for i in range(7):
        c.circle(cx - w // 2 + 24 + (i * 37) % (w - 40),
                 top + h - 24 - (i * 23) % max(20, fill - 30), 7, COOKIE_DARK)
    c.rect(cx - w // 2 - 10, top - 30, cx + w // 2 + 10, top - 4, INK)
    c.rect(cx - w // 2 - 5, top - 26, cx + w // 2 + 5, top - 8, JAR_LID)
    c.rect(cx - w // 2 + 14, top + 18, cx - w // 2 + 26, top + h - 30, WHITE)


def draw():
    c = Canvas(W, H, WALL)

    # --- Kitchen backdrop: tiled wall, hanging pans, floor ---
    for x in range(0, W, 120):
        c.rect(x, 0, x + 3, 700, TILE)
    for y in range(0, 720, 120):
        c.rect(0, y, W, y + 3, TILE)
    c.rect(0, 700, W, H, FLOOR)
    for x in range(-200, W, 180):
        c.line(x, H, x + 140, 700, FLOOR_LINE, 5)
    c.rect(0, 694, W, 706, INK)

    # Window with moonlight (night raid), top-left. No letters anywhere.
    c.rect(56, 52, 316, 292, INK)
    c.rect(68, 64, 304, 280, (52, 74, 120))
    c.circle(248, 116, 34, (250, 232, 160))
    c.circle(232, 104, 30, (52, 74, 120))
    for sx, sy in [(104, 100), (150, 160), (110, 220), (270, 210), (190, 90)]:
        c.sparkle(sx, sy, 12, WHITE)
    c.rect(180, 64, 192, 280, INK)
    c.rect(68, 166, 304, 178, INK)

    # Hanging utensils, top centre (simple silhouettes).
    c.rect(380, 70, 620, 82, INK)
    for ux in (420, 500, 580):
        c.line(ux, 82, ux, 130, INK, 6)
        c.circle(ux, 158, 28, (170, 176, 186))
        c.circle(ux, 158, 19, (210, 216, 224))

    # --- Counter on the right, cabinets below ---
    c.rect(640, 492, 1180, 716, INK)
    c.rect(652, 504, 1168, 704, CABINET)
    for dx in (790, 940, 1090):
        c.rect(dx, 504, dx + 6, 704, CABINET_DARK)
    for hx in (735, 885, 1035):
        c.circle(hx, 560, 10, SPARK)
    c.rect(616, 452, 1196, 500, INK)
    c.rect(624, 458, 1188, 492, COUNTER_TOP)
    c.rect(624, 458, 1188, 468, (178, 124, 84))

    # Snack jars and goodies on the counter.
    jar(c, 1046, 300, 150, 156, 96)          # tall cookie jar
    jar(c, 900, 356, 104, 100, 58)           # smaller jar
    # Open bag of snacks leaning by the jars.
    c.poly([(1120, 452), (1140, 356), (1184, 368), (1180, 452)], INK)
    c.poly([(1128, 446), (1146, 366), (1176, 376), (1172, 446)], (238, 150, 60))
    c.circle(1158, 408, 20, WHITE)
    cookie(c, 1158, 408, 15)
    # Cookies spilled across the counter top.
    cookie(c, 796, 446, 30)
    cookie(c, 856, 452, 24)
    cookie(c, 1000, 448, 26)
    cookie(c, 742, 456, 20)

    # --- The guard dog: big, dopey, thrilled to help ---
    # Wagging tail with motion arcs (left side).
    c.arc(196, 560, 120, 150, math.radians(120), math.radians(215), INK, 10)
    c.arc(196, 560, 92, 118, math.radians(125), math.radians(210), DOG_DARK, 8)
    c.line(300, 640, 176, 540, INK, 46)
    c.line(300, 640, 182, 546, DOG, 34)
    c.circle(176, 540, 30, DOG_LIGHT)

    # Hind legs and feet planted on the floor.
    c.ellipse(352, 742, 62, 96, INK)
    c.ellipse(352, 742, 50, 84, DOG)
    c.ellipse(520, 742, 62, 96, INK)
    c.ellipse(520, 742, 50, 84, DOG)
    c.ellipse(336, 836, 76, 30, INK)
    c.ellipse(336, 832, 64, 22, DOG_LIGHT)
    c.ellipse(540, 836, 76, 30, INK)
    c.ellipse(540, 832, 64, 22, DOG_LIGHT)
    for tx in (312, 344, 516, 548):
        c.line(tx, 820, tx, 842, INK, 5)

    # Body leaning eagerly toward the counter.
    c.ellipse(438, 600, 168, 196, INK)
    c.ellipse(438, 600, 154, 182, DOG)
    c.ellipse(472, 640, 96, 132, DOG_LIGHT)

    # Front legs stretched up, one paw cupped right under the raccoon's
    # feet so the "boost" reads clearly, the other bracing the counter.
    c.line(540, 540, 706, 474, INK, 58)
    c.line(540, 540, 706, 474, DOG, 44)
    c.line(500, 600, 640, 526, INK, 54)
    c.line(500, 600, 640, 526, DOG, 40)
    c.ellipse(716, 480, 52, 32, INK)
    c.ellipse(716, 478, 42, 23, DOG_LIGHT)
    for toe_x in (692, 716, 740):
        c.line(toe_x, 464, toe_x, 484, INK, 5)
    c.ellipse(648, 532, 42, 30, INK)
    c.ellipse(648, 532, 32, 21, DOG_LIGHT)

    # Head: floppy ears, huge proud grin, tongue out.
    c.ellipse(322, 330, 58, 118, INK)
    c.ellipse(322, 330, 46, 104, EAR)
    c.ellipse(560, 322, 56, 112, INK)
    c.ellipse(560, 322, 44, 98, EAR)
    c.ellipse(442, 330, 148, 132, INK)
    c.ellipse(442, 330, 134, 118, DOG)
    c.ellipse(442, 262, 84, 52, DOG_LIGHT)          # forehead patch
    # Muzzle and nose.
    c.ellipse(462, 398, 92, 62, INK)
    c.ellipse(462, 398, 80, 51, DOG_LIGHT)
    c.ellipse(492, 372, 28, 20, NOSE)
    c.ellipse(482, 365, 10, 7, WHITE)
    # Beaming closed-happy eyes (upward arcs) and raised brows.
    c.arc(386, 322, 30, 24, math.radians(200), math.radians(340), INK, 9)
    c.arc(492, 314, 30, 24, math.radians(200), math.radians(340), INK, 9)
    c.arc(386, 292, 34, 20, math.radians(210), math.radians(330), EAR, 8)
    c.arc(492, 284, 34, 20, math.radians(210), math.radians(330), EAR, 8)
    # Rosy cheeks.
    c.ellipse(340, 386, 30, 18, CHEEK)
    c.ellipse(548, 378, 26, 16, CHEEK)
    # Wide open grin with lolling tongue.
    c.arc(462, 398, 62, 46, math.radians(15), math.radians(165), INK, 10)
    c.ellipse(486, 448, 30, 42, INK)
    c.ellipse(486, 448, 21, 34, TONGUE)
    c.line(486, 424, 486, 472, (214, 84, 108), 5)
    # Collar with a bone-shaped tag (no letters).
    c.arc(442, 420, 118, 96, math.radians(25), math.radians(155), COLLAR, 30)
    bx, by = 452, 512
    c.circle(bx - 20, by - 10, 13, WHITE)
    c.circle(bx - 20, by + 10, 13, WHITE)
    c.circle(bx + 20, by - 10, 13, WHITE)
    c.circle(bx + 20, by + 10, 13, WHITE)
    c.rect(bx - 22, by - 9, bx + 22, by + 9, WHITE)

    # --- Tiny raccoon intruder, boosted up, cheeks stuffed ---
    # Striped tail curling behind.
    c.line(726, 420, 648, 356, INK, 44)
    c.line(726, 420, 648, 356, RACCOON, 32)
    for t in (0.25, 0.5, 0.75):
        tx, ty = 726 + (648 - 726) * t, 420 + (356 - 420) * t
        c.line(tx - 8, ty - 14, tx + 8, ty + 14, RACCOON_DARK, 12)
    # Body perched on the dog's paws at the counter edge.
    c.ellipse(756, 402, 74, 66, INK)
    c.ellipse(756, 402, 62, 54, RACCOON)
    c.ellipse(772, 420, 38, 36, RACCOON_LIGHT)
    # Little feet gripping the counter edge.
    c.ellipse(716, 462, 30, 16, INK)
    c.ellipse(716, 460, 22, 10, RACCOON_DARK)
    c.ellipse(800, 462, 30, 16, INK)
    c.ellipse(800, 460, 22, 10, RACCOON_DARK)
    # One paw hoists a stolen cookie triumphantly, the other clutches one.
    c.line(800, 392, 876, 322, INK, 30)
    c.line(800, 392, 876, 322, RACCOON, 20)
    cookie(c, 892, 306, 30)
    c.circle(876, 322, 16, RACCOON_DARK)
    c.line(730, 420, 664, 452, INK, 28)
    c.line(730, 420, 664, 452, RACCOON, 18)
    cookie(c, 648, 458, 30)
    c.circle(668, 448, 15, RACCOON_DARK)
    # Head: pointy ears, bandit mask, bulging stuffed cheeks.
    c.poly([(716, 316), (700, 262), (752, 292)], INK)
    c.poly([(720, 308), (710, 276), (744, 296)], RACCOON)
    c.poly([(796, 300), (824, 252), (838, 312)], INK)
    c.poly([(800, 298), (820, 268), (828, 304)], RACCOON)
    c.ellipse(772, 330, 68, 58, INK)
    c.ellipse(772, 330, 57, 47, RACCOON)
    # Stuffed cheeks bulging either side of the muzzle.
    c.ellipse(722, 362, 34, 30, INK)
    c.ellipse(722, 362, 25, 22, RACCOON_LIGHT)
    c.ellipse(822, 356, 34, 30, INK)
    c.ellipse(822, 356, 25, 22, RACCOON_LIGHT)
    c.ellipse(772, 366, 36, 27, RACCOON_LIGHT)
    # Bandit mask across the eyes.
    c.ellipse(772, 322, 56, 24, RACCOON_DARK)
    c.circle(748, 320, 11, WHITE)
    c.circle(796, 320, 11, WHITE)
    c.circle(750, 322, 6, INK)
    c.circle(798, 322, 6, INK)
    # Tiny nose and a cookie crammed at the mouth corner.
    c.ellipse(772, 356, 13, 9, NOSE)
    c.arc(772, 362, 22, 15, math.radians(20), math.radians(160), INK, 6)
    cookie(c, 812, 384, 20)
    # Crumbs flying.
    for cx_, cy_ in [(700, 330), (838, 300), (760, 262), (860, 420), (690, 500)]:
        c.circle(cx_, cy_, 6, COOKIE)
        c.circle(cx_ + 14, cy_ + 10, 4, COOKIE_DARK)

    # --- Joy markers: hearts and sparkles, still no words ---
    c.heart(610, 210, 30, HEART)
    c.heart(690, 150, 22, HEART)
    c.heart(560, 130, 18, HEART)
    c.sparkle(660, 280, 22, SPARK)
    c.sparkle(980, 200, 26, SPARK)
    c.sparkle(1090, 150, 18, SPARK)
    c.sparkle(360, 140, 18, SPARK)

    # A cookie dropped on the floor, forgotten in the excitement.
    cookie(c, 880, 812, 34)
    cookie(c, 180, 806, 26)

    return c


def main():
    canvas = draw()
    canvas.save_png(OUT)
    print(f"wrote {OUT} ({W}x{H})")


if __name__ == "__main__":
    main()
