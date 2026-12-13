#!/usr/bin/env python3
"""The Cat Is Innocent: one flat-illustration PNG, drawn with the stdlib only.

An angelic, haloed cat sits in perfect composure beside a birthday cake.
The cake has a huge scalloped bite missing from the side facing the cat,
and there is pink frosting on the cat's cheek, whiskers and one paw.
No caption: the alibi and the evidence collide in a single frame.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor, box-downsampled for anti-aliased edges

WALL = (250, 231, 196)
WALL_DOT = (244, 214, 168)
TABLE = (82, 148, 138)
TABLE_EDGE = (58, 112, 104)
SHADOW = (66, 124, 115)
INK = (66, 40, 34)
ORANGE = (243, 146, 58)
ORANGE_DARK = (214, 106, 38)
CREAM = (255, 240, 214)
PINK = (244, 114, 158)
PINK_LIGHT = (252, 183, 205)
PINK_DEEP = (224, 74, 128)
SPONGE = (255, 219, 148)
CHERRY = (206, 44, 62)
GOLD = (250, 196, 64)
GOLD_LIGHT = (255, 226, 130)
WHITE = (255, 252, 246)
TEAL = (44, 128, 140)


class Canvas:
    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.buf = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        row = y * self.w * 3
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)

    def polyline(self, points, width, color):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.line(x1, y1, x2, y2, width, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color):
        pts = []
        steps = 40
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, fill)

    def outlined_polygon(self, points, fill, outline=INK, shrink=0.90):
        self.polygon(points, outline)
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        inner = [(cx + (x - cx) * shrink, cy + (y - cy) * shrink) for x, y in points]
        self.polygon(inner, fill)

    def rounded_rect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def outlined_rounded_rect(self, x, y, w, h, r, fill, outline=INK, ow=7):
        self.rounded_rect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        self.rounded_rect(x, y, w, h, r, fill)

    def downsample(self):
        """Box-downsample the supersampled buffer to W x H RGB bytes."""
        src, sw = self.buf, self.w * 3
        out = bytearray(W * H * 3)
        for y in range(H):
            r0 = (2 * y) * sw
            r1 = r0 + sw
            o = y * W * 3
            for x in range(W):
                i = x * 6
                j = o + x * 3
                out[j] = (src[r0 + i] + src[r0 + i + 3] +
                          src[r1 + i] + src[r1 + i + 3]) >> 2
                out[j + 1] = (src[r0 + i + 1] + src[r0 + i + 4] +
                              src[r1 + i + 1] + src[r1 + i + 4]) >> 2
                out[j + 2] = (src[r0 + i + 2] + src[r0 + i + 5] +
                              src[r1 + i + 2] + src[r1 + i + 5]) >> 2
        return bytes(out)


def draw_background(c):
    c.rect(0, 0, W, H, WALL)
    # faint wallpaper dots
    for row, y in enumerate(range(70, 760, 92)):
        for x in range(60 + (46 if row % 2 else 0), W, 92):
            c.circle(x, y, 9, WALL_DOT)
    # party bunting across the top corners
    for (x0, x1, sag) in ((-30, 430, 96), (594, 1054, 96)):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((x0 + (x1 - x0) * t,
                        18 + sag * 4 * t * (1 - t) * 0.62))
        c.polyline(pts, 5, INK)
        flag_colors = (PINK, TEAL, GOLD, PINK_DEEP)
        for k in range(6):
            t = 0.09 + k * 0.165
            fx = x0 + (x1 - x0) * t
            fy = 18 + sag * 4 * t * (1 - t) * 0.62
            c.polygon([(fx - 34, fy), (fx + 34, fy), (fx, fy + 72)],
                      flag_colors[k % len(flag_colors)])
    # tabletop the cat and cake share
    c.rect(0, 792, W, H - 792, TABLE)
    c.rect(0, 792, W, 16, TABLE_EDGE)
    c.ellipse(330, 868, 235, 34, SHADOW)
    c.ellipse(735, 868, 245, 34, SHADOW)


def draw_cake(c):
    # stand
    c.ellipse(735, 884, 120, 20, INK)
    c.ellipse(735, 878, 112, 18, TEAL)
    c.rect(716, 812, 38, 62, INK)
    c.rect(722, 812, 26, 62, TEAL)
    c.ellipse(735, 812, 238, 36, INK)
    c.ellipse(735, 806, 230, 34, (196, 226, 222))
    # bottom tier
    c.outlined_rounded_rect(558, 612, 354, 188, 26, PINK_LIGHT)
    c.rect(558, 700, 354, 20, PINK)
    # top tier
    c.outlined_rounded_rect(598, 452, 274, 176, 24, WHITE)
    c.rect(598, 540, 274, 18, PINK_LIGHT)
    # frosting cap with drips
    c.ellipse(735, 456, 140, 34, INK)
    c.ellipse(735, 450, 133, 32, PINK)
    for x, ln in ((622, 44), (672, 62), (726, 40), (782, 58), (834, 42)):
        c.line(x, 462, x, 462 + ln, 30, PINK)
        c.circle(x, 462 + ln, 15, PINK)
    # sprinkles on the bottom tier
    sprinkles = ((620, 660), (700, 648), (786, 664), (858, 650),
                 (652, 752), (742, 758), (830, 746), (612, 724), (876, 716))
    for i, (x, y) in enumerate(sprinkles):
        col = (TEAL, GOLD, PINK_DEEP)[i % 3]
        c.line(x - 11, y + 6, x + 11, y - 6, 9, col)
    # cherries that survived
    for x, y in ((700, 424), (788, 416), (852, 436)):
        c.arc(x + 8, y - 18, 16, 20, 200, 330, 5, (90, 130, 60))
        c.outlined_ellipse(x, y, 27, 25, CHERRY, ow=5)
        c.circle(x - 9, y - 9, 7, (255, 170, 180))
    # two candles, one knocked crooked
    for x, tilt in ((742, 0), (820, 26)):
        top_x = x + tilt
        c.line(x, 448, top_x, 356, 26, INK)
        c.line(x, 448, top_x, 356, 17, TEAL)
        c.line(x + tilt * 0.3 - 6, 420, x + tilt * 0.55 + 6, 398, 8, WHITE)
        c.ellipse(top_x, 330, 15, 26, GOLD)
        c.ellipse(top_x, 336, 7, 14, (255, 244, 190))
    # THE BITE: scalloped mouthful gone from the side facing the cat.
    # Wall-coloured cuts first, then pale sponge just inside each cut so
    # the bite reads as exposed cake interior, not a hole in the picture.
    bites = ((608, 482, 52), (600, 552, 58), (608, 618, 48))
    # Clean scalloped notches cut into the cake's silhouette, each
    # rimmed in ink like the rest of the outline. Wallpaper dots are
    # restored inside the missing chunk so it reads as background --
    # cake that is simply, incriminatingly, not there any more.
    for x, y, r in bites:
        c.circle(x, y, r, WALL)
    for row, y in enumerate(range(70, 760, 92)):
        for x in range(60 + (46 if row % 2 else 0), W, 92):
            if any((x - bx) ** 2 + (y - by) ** 2 < (br - 6) ** 2
                   for bx, by, br in bites):
                c.circle(x, y, 9, WALL_DOT)
    for x, y, r in bites:
        c.arc(x, y, r - 3, r - 3, -78, 78, 7, INK)
    # crumbs scattered toward the suspect
    for x, y, r in ((548, 806, 11), (512, 830, 8), (566, 842, 7),
                    (486, 800, 6), (596, 818, 6)):
        c.circle(x, y, r, SPONGE)
        c.circle(x - 2, y - 2, r // 2, (240, 196, 120))


def draw_cat(c):
    cx = 330
    # tail curled neatly around the front, tip tucked in like a saint
    tail_pts = []
    for i in range(41):
        a = math.radians(-38 + 216 * i / 40)
        tail_pts.append((cx + 196 * math.cos(a), 716 + 118 * math.sin(a)))
    c.polyline(tail_pts, 58, INK)
    c.polyline(tail_pts, 44, ORANGE)
    for i in (6, 12, 18, 24, 30):
        x, y = tail_pts[i]
        c.line(x - 4, y - 20, x + 4, y + 20, 13, ORANGE_DARK)
    # sitting body: wide haunches, upright chest
    c.outlined_ellipse(cx, 692, 186, 162, ORANGE)
    c.outlined_ellipse(cx, 616, 128, 168, ORANGE)
    c.ellipse(cx, 652, 82, 118, CREAM)  # chest bib
    # haunch stripes
    for sx, sy in ((196, 640), (186, 700), (464, 640), (474, 700)):
        c.line(sx - 22, sy, sx + 22, sy + 12, 14, ORANGE_DARK)
    # front legs straight down, paws together: the posture of innocence
    for lx in (282, 344):
        c.outlined_rounded_rect(lx, 646, 48, 196, 22, ORANGE, ow=6)
    c.outlined_ellipse(306, 848, 42, 24, CREAM, ow=6)
    c.outlined_ellipse(368, 848, 42, 24, CREAM, ow=6)
    for px in (292, 320, 354, 382):  # toe lines
        c.line(px, 834, px, 856, 5, INK)
    # frosting on the right paw -- Exhibit A
    c.ellipse(368, 842, 34, 17, PINK)
    c.circle(348, 830, 13, PINK)
    c.circle(388, 832, 11, PINK)
    c.circle(366, 826, 9, PINK_LIGHT)
    # ears
    c.outlined_polygon([(212, 300), (238, 128), (348, 224)], ORANGE, shrink=0.92)
    c.outlined_polygon([(448, 300), (422, 128), (312, 224)], ORANGE, shrink=0.92)
    c.polygon([(240, 272), (254, 176), (316, 228)], PINK_LIGHT)
    c.polygon([(420, 272), (406, 176), (344, 228)], PINK_LIGHT)
    # head
    c.outlined_ellipse(cx, 368, 158, 146, ORANGE)
    c.ellipse(cx, 436, 96, 66, CREAM)  # muzzle
    # forehead and cheek stripes
    for sx in (292, 330, 368):
        c.line(sx, 232, sx, 276, 15, ORANGE_DARK)
    for sx, sy, dx in ((196, 380, 34), (200, 424, 30), (464, 380, -34), (460, 424, -30)):
        c.line(sx, sy, sx + dx, sy + 10, 13, ORANGE_DARK)
    # blush
    c.ellipse(238, 438, 30, 17, (250, 178, 150))
    c.ellipse(422, 438, 30, 17, (250, 178, 150))
    # serenely closed eyes: far too calm
    c.arc(268, 376, 34, 26, 195, 345, 11, INK)
    c.arc(392, 376, 34, 26, 195, 345, 11, INK)
    # raised innocent brows
    c.arc(268, 330, 30, 16, 200, 340, 7, ORANGE_DARK)
    c.arc(392, 330, 30, 16, 200, 340, 7, ORANGE_DARK)
    # nose and a tiny, blameless mouth
    c.outlined_polygon([(312, 420), (348, 420), (330, 442)], PINK_DEEP, shrink=0.88)
    c.arc(314, 448, 17, 14, 15, 165, 7, INK)
    c.arc(346, 448, 17, 14, 15, 165, 7, INK)
    # whiskers
    for y, dy in ((424, -16), (444, 0), (464, 18)):
        c.line(252, y, 128, y + dy, 6, INK)
        c.line(408, y, 532, y + dy, 6, INK)
    # frosting smear on the cheek and blobs on the whiskers -- Exhibit B
    c.ellipse(438, 452, 40, 24, PINK)
    c.circle(466, 436, 17, PINK)
    c.circle(420, 474, 14, PINK)
    c.line(452, 468, 452, 500, 13, PINK)  # one guilty drip
    c.circle(452, 504, 9, PINK)
    for x, y, r in ((512, 410, 15), (528, 446, 12), (500, 480, 11)):
        c.circle(x, y, r, PINK)
        c.circle(x - 4, y - 4, r // 2, PINK_LIGHT)
    # the halo, worn with complete sincerity
    halo_pts = []
    tilt = math.radians(-7)
    for i in range(49):
        a = 2 * math.pi * i / 48
        ex, ey = 122 * math.cos(a), 30 * math.sin(a)
        halo_pts.append((cx + ex * math.cos(tilt) - ey * math.sin(tilt),
                         148 + ex * math.sin(tilt) + ey * math.cos(tilt)))
    c.polyline(halo_pts + [halo_pts[0]], 24, (196, 138, 30))
    c.polyline(halo_pts + [halo_pts[0]], 15, GOLD)
    c.arc(cx - 58, 140, 52, 13, 180, 300, 7, GOLD_LIGHT)
    # sparkles of virtue
    for x, y, s in ((150, 210, 22), (516, 196, 18), (120, 330, 15)):
        c.polygon([(x, y - s), (x + s // 4, y - s // 4), (x + s, y),
                   (x + s // 4, y + s // 4), (x, y + s),
                   (x - s // 4, y + s // 4), (x - s, y),
                   (x - s // 4, y - s // 4)], GOLD)


def draw_pawprints(c):
    """One pink frosting pawprint trail: cake to cat. Case closed."""
    for x, y, s in ((520, 884, 1.0), (466, 906, 0.92)):
        c.ellipse(x, y, 21 * s, 16 * s, PINK_DEEP)
        for dx, dy in ((-24, -16), (-8, -24), (9, -24), (25, -15)):
            c.ellipse(x + dx * s, y + dy * s, 8 * s, 10 * s, PINK_DEEP)


def write_png(path, rgb):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    canvas = Canvas()
    draw_background(canvas)
    draw_cake(canvas)
    draw_cat(canvas)
    draw_pawprints(canvas)
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, canvas.downsample())
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
