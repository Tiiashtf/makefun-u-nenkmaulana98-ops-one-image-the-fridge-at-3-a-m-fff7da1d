#!/usr/bin/env python3
"""
One Image: The Fridge at 3 A.M.
================================

Writes ONE image to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png):
the inside of a fridge at 3 a.m., where the food is living its secret
night life.

The joke, readable in two seconds at thumbnail size: the leftovers are
holding a secret midnight meeting. Five leftover containers sit around a
plate; one stands on a little box at the head of the table, presenting a
flip chart whose pie chart is a literal pie with a slice missing. Below,
a milk carton stands guard with a flashlight while a jar of pickles
watches. Up top, a cake with a slice already gone. A little digital clock
on the wall reads 3:00.

Drawn programmatically with the Python standard library only -- no image
assets, no fonts, no AI generation. The PNG encoder, the raster drawing
primitives and the 7-segment clock digits are all written here, so the
program runs in a bare sandbox with no network and no third-party
packages. The scene is rendered at 2x and downsampled for smooth edges.

Usage:  python3 main.py
Output: /output/entry.png  (1024x1024, well under 1 MiB)
"""

import math
import os
import struct
import zlib

# --------------------------------------------------------------------------
# Canvas: RGB bytearray, rendered at 2x and downsampled at the end.
# --------------------------------------------------------------------------

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS
H = SIZE * SS

canvas = bytearray(W * H * 3)


def C(hexstr):
    """'#rrggbb' -> (r, g, b)."""
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def span(y, x0, x1, color, alpha=255):
    """Fill a horizontal run on row y (render-space coords)."""
    if y < 0 or y >= H:
        return
    x0 = _clip(int(x0), 0, W)
    x1 = _clip(int(x1), 0, W)
    if x1 <= x0:
        return
    r, g, b = color
    base = (y * W + x0) * 3
    n = x1 - x0
    if alpha >= 255:
        canvas[base:base + n * 3] = bytes((r, g, b)) * n
    else:
        inv = 255 - alpha
        for i in range(n):
            o = base + i * 3
            canvas[o] = (r * alpha + canvas[o] * inv) // 255
            canvas[o + 1] = (g * alpha + canvas[o + 1] * inv) // 255
            canvas[o + 2] = (b * alpha + canvas[o + 2] * inv) // 255


def rect(x0, y0, x1, y1, color, alpha=255):
    """Axis-aligned rectangle. Coords in 1024-space, scaled internally."""
    x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
    for y in range(int(y0), int(y1)):
        span(y, x0, x1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    """Filled ellipse. Coords in 1024-space, scaled internally."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rx <= 0 or ry <= 0:
        return
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        span(y, cx - dx, cx + dx, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=255):
    """Filled polygon (scanline). Points in 1024-space."""
    pts = [(x * SS, y * SS) for x, y in points]
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = pts[i]
            x1, yy1 = pts[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y - yy0) / (yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color, alpha)


def rrect(x0, y0, x1, y1, rad, color, alpha=255):
    """Filled rounded rectangle. Coords in 1024-space."""
    rect(x0 + rad, y0, x1 - rad, y1, color, alpha)
    rect(x0, y0 + rad, x1, y1 - rad, color, alpha)
    ellipse(x0 + rad, y0 + rad, rad, rad, color, alpha)
    ellipse(x1 - rad, y0 + rad, rad, rad, color, alpha)
    ellipse(x0 + rad, y1 - rad, rad, rad, color, alpha)
    ellipse(x1 - rad, y1 - rad, rad, rad, color, alpha)


def line(x0, y0, x1, y1, color, width=2, alpha=255):
    """Thick line, drawn as a chain of circles. Coords in 1024-space."""
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    steps = max(1, int(dist * SS / max(1, width * SS * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + dx * t, y0 + dy * t, width / 2, color, alpha)


def arc(cx, cy, r, a0, a1, color, width=2, alpha=255):
    """Arc from angle a0 to a1 (degrees, 0 = east, positive clockwise
    because screen y grows downwards)."""
    steps = max(2, int(abs(a1 - a0) / 6))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2,
               color, alpha)


def vgrad(x0, y0, x1, y1, c0, c1):
    """Vertical gradient between two colours. Coords in 1024-space."""
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, y1 - y0)
        col = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
        span(y * SS, x0 * SS, x1 * SS, col)
        if SS > 1:
            span(y * SS + 1, x0 * SS, x1 * SS, col)


def glow(cx, cy, rx, ry, color, max_alpha=46, rings=14):
    """Soft radial glow: concentric ellipses fading outwards."""
    for i in range(rings, 0, -1):
        t = i / rings
        a = int(max_alpha * (1 - t) * (1 - t))
        if a <= 0:
            continue
        ellipse(cx, cy, rx * t, ry * t, color, a)


# --------------------------------------------------------------------------
# Small helpers: faces, 7-segment digits, food containers.
# --------------------------------------------------------------------------

DARK = C("#20242a")


def face(cx, cy, look_dx, look_dy, eye_r=7, gap=13):
    """Two eyes looking in (look_dx, look_dy) and a small smile."""
    for s in (-1, 1):
        ex = cx + s * gap
        ey = cy
        circle(ex, ey, eye_r, C("#ffffff"))
        circle(ex + look_dx * 3, ey + look_dy * 3, eye_r * 0.5, DARK)
    arc(cx, cy + 12, 9, 20, 160, DARK, width=3)


def sleepy_face(cx, cy):
    """Closed, sleeping eyes: two downward curves."""
    arc(cx - 13, cy, 7, 200, 340, DARK, width=3)
    arc(cx + 13, cy, 7, 200, 340, DARK, width=3)


SEGMENTS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd",
    "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
    "8": "abcdefg", "9": "abcdfg",
}


def seg_digit(x, y, w, h, digit, color):
    """One 7-segment digit. (x, y) top-left, in 1024-space."""
    t = max(2, w // 5)
    segs = SEGMENTS[digit]
    hw, hh = w, h
    if "a" in segs:
        rect(x + t, y, x + hw - t, y + t, color)
    if "g" in segs:
        rect(x + t, y + hh // 2 - t // 2, x + hw - t,
             y + hh // 2 + t // 2, color)
    if "d" in segs:
        rect(x + t, y + hh - t, x + hw - t, y + hh, color)
    if "f" in segs:
        rect(x, y + t, x + t, y + hh // 2 - t // 2, color)
    if "b" in segs:
        rect(x + hw - t, y + t, x + hw, y + hh // 2 - t // 2, color)
    if "e" in segs:
        rect(x, y + hh // 2 + t // 2, x + t, y + hh - t, color)
    if "c" in segs:
        rect(x + hw - t, y + hh // 2 + t // 2, x + hw, y + hh - t, color)


def clock(x, y, text, color):
    """Tiny digital clock reading, e.g. '3:00', in 7-segment digits."""
    dw, dh, gap = 24, 44, 7
    cx = x
    for ch in text:
        if ch == ":":
            circle(cx + 5, y + 14, 3, color)
            circle(cx + 5, y + 30, 3, color)
            cx += 12
        else:
            seg_digit(cx, y, dw, dh, ch, color)
            cx += dw + gap


def container(cx, base_y, w, h, body, lid, look=(0, 0), face_y=None):
    """A leftover tub: rounded body + lid, with a face. (cx, base_y) is
    the bottom-centre of the body; the lid sits on top."""
    x0, x1 = cx - w / 2, cx + w / 2
    y1 = base_y
    y0 = base_y - h
    rrect(x0, y0, x1, y1, 10, body)
    # lid: slightly wider, overhanging
    rrect(x0 - 6, y0 - 14, x1 + 6, y0 + 2, 7, lid)
    # lid highlight
    rect(x0 - 2, y0 - 11, x1 + 2, y0 - 7, C("#ffffff"), alpha=36)
    fy = face_y if face_y is not None else y0 + h * 0.45
    face(cx, fy, look[0], look[1])


# --------------------------------------------------------------------------
# The scene: inside of a fridge at 3 a.m.
# --------------------------------------------------------------------------

def draw_scene():
    # -- back wall: dark navy, lighter towards the bulb -------------------
    vgrad(0, 0, SIZE, SIZE, C("#1c3049"), C("#0b1826"))
    # side walls, darker
    vgrad(0, 0, 58, SIZE, C("#0d1a29"), C("#081222"))
    vgrad(SIZE - 58, 0, SIZE, SIZE, C("#0d1a29"), C("#081222"))
    # door-frame border
    rect(0, 0, SIZE, 22, C("#050b12"))
    rect(0, SIZE - 22, SIZE, SIZE, C("#050b12"))
    rect(0, 0, 22, SIZE, C("#050b12"))
    rect(SIZE - 22, 0, SIZE, SIZE, C("#050b12"))

    # -- condensation speckles on the back wall ----------------------------
    import random
    rng = random.Random(304)
    for _ in range(46):
        x = rng.uniform(70, SIZE - 70)
        y = rng.uniform(120, 860)
        circle(x, y, rng.uniform(1.5, 3.5), C("#9fc3e8"),
               alpha=rng.randint(14, 34))

    # -- fridge bulb + glow -------------------------------------------------
    glow(512, 84, 400, 310, C("#ffd98a"), max_alpha=40, rings=48)
    polygon([(470, 96), (554, 96), (880, 620), (144, 620)],
            C("#ffe6a8"), alpha=16)
    rrect(468, 24, 556, 62, 8, C("#31465e"))
    ellipse(512, 82, 30, 20, C("#fff3c4"))
    ellipse(512, 82, 16, 11, C("#ffffff"))

    # -- little digital clock: 3:00 ----------------------------------------
    rrect(806, 44, 952, 104, 10, C("#0a1b2e"))
    rect(806, 44, 952, 52, C("#2e4a68"))
    clock(824, 56, "3:00", C("#ffb84d"))

    # -- shelves -------------------------------------------------------------
    for sy in (300, 610, 890):
        rect(58, sy, SIZE - 58, sy + 5, C("#4a6c92"))
        rect(58, sy + 5, SIZE - 58, sy + 17, C("#2a4560"))
        rect(58, sy + 17, SIZE - 58, sy + 23, C("#16283c"))

    # -- TOP SHELF: cake with a slice already gone, jam jar, bottle ---------
    # cake plate
    ellipse(330, 296, 100, 15, C("#d8dee6"))
    ellipse(330, 292, 100, 14, C("#eef1f5"))
    # cake body
    rrect(252, 214, 408, 292, 12, C("#f7e8c8"))
    # frosting + drip
    rrect(252, 214, 408, 240, 12, C("#fff6e0"))
    for dx, dl in ((272, 18), (312, 26), (356, 16), (388, 22)):
        ellipse(dx, 240, 9, dl / 2 + 6, C("#fff6e0"))
    # the missing slice: a wedge cut out of the cake's right side
    polygon([(408, 214), (408, 292), (330, 292), (352, 252)],
            C("#8a5a2b"))
    polygon([(352, 252), (408, 252), (408, 292), (330, 292)],
            C("#c89b6a"))
    # crumbs where the slice was
    for cx, cy, cr in ((392, 296, 3), (404, 298, 2), (380, 298, 2)):
        circle(cx, cy, cr, C("#c89b6a"))
    # jam jar
    rrect(592, 196, 668, 300, 10, C("#b03a2e"))
    rrect(592, 196, 668, 214, 10, C("#922b21"))
    rect(600, 184, 660, 198, C("#d5a623"))
    circle(630, 250, 12, C("#ffffff"), alpha=40)
    # green bottle
    rrect(748, 168, 812, 300, 10, C("#2e7d32"))
    rect(768, 148, 792, 170, C("#1b5e20"))
    rect(748, 240, 812, 258, C("#f5f5f0"), alpha=200)

    # -- MIDDLE SHELF: THE MEETING ------------------------------------------
    # flip chart (easel + board) behind the table, right of the presenter
    line(668, 470, 640, 560, C("#8a6d3b"), width=6)
    line(752, 470, 780, 560, C("#8a6d3b"), width=6)
    rrect(642, 330, 778, 472, 6, C("#f4f1e6"))
    rect(642, 330, 778, 338, C("#d8cfb8"))
    # the pie chart: a literal pie with a slice missing
    circle(710, 402, 46, C("#e74c3c"))
    polygon([(710, 402), (748, 372), (756, 420), (724, 442)],
            C("#f4f1e6"))
    arc(710, 402, 46, -38, 62, C("#f4f1e6"), width=4)
    # the missing slice, served on a tiny plate beside the chart
    polygon([(800, 486), (826, 470), (834, 496)], C("#e74c3c"))
    ellipse(812, 500, 22, 6, C("#d8dee6"))

    # the table: one big plate
    ellipse(512, 566, 216, 34, C("#aeb9c4"))
    ellipse(512, 560, 216, 32, C("#e8edf1"))
    ellipse(512, 560, 170, 24, C("#c9d3dc"))

    # the presenter: standing on a little box at the head of the table
    rect(476, 500, 548, 522, C("#8a6d3b"))
    rect(476, 500, 548, 506, C("#a67c52"))
    container(512, 500, 82, 118, C("#e67e22"), C("#d35400"),
              look=(1, 0), face_y=440)
    # pointer stick towards the pie chart
    line(548, 446, 648, 402, C("#d8c08a"), width=5)
    circle(650, 401, 5, C("#d8c08a"))

    # the four seated leftovers, all facing the presenter, standing on
    # the shelf around the table
    container(322, 610, 76, 92, C("#27ae60"), C("#1e8449"),
              look=(1, -1), face_y=559)
    container(700, 610, 76, 92, C("#c0392b"), C("#922b21"),
              look=(-1, -1), face_y=559)
    container(408, 610, 72, 82, C("#2471a3"), C("#1a5276"),
              look=(1, -1), face_y=565)
    container(606, 610, 72, 82, C("#7d3c98"), C("#5b2c6f"),
              look=(-1, -1), face_y=565)
    # little arms resting on the table
    line(360, 540, 396, 556, C("#27ae60"), width=6)
    line(664, 540, 628, 556, C("#c0392b"), width=6)

    # -- BOTTOM SHELF: milk on guard, pickles watching, eggs asleep --------
    # milk carton standing guard, flashlight in hand
    polygon([(150, 890), (150, 742), (168, 706), (216, 706), (234, 742),
             (234, 890)], C("#f5f5f0"))
    polygon([(168, 706), (192, 682), (216, 706)], C("#dfe7ee"))
    rect(182, 668, 202, 684, C("#2471a3"))
    rect(150, 800, 234, 838, C("#2471a3"))
    face(192, 780, 1, 0, eye_r=6, gap=11)
    # flashlight + beam
    rrect(232, 792, 262, 812, 4, C("#3a3f45"))
    circle(262, 802, 8, C("#ffe9a8"))
    polygon([(266, 794), (266, 810), (470, 838), (470, 766)],
            C("#ffe9a8"), alpha=42)
    ellipse(452, 802, 26, 30, C("#ffe9a8"), alpha=26)

    # egg carton, asleep, with two little z's drifting up
    rrect(430, 836, 594, 890, 10, C("#d8cfb8"))
    for ex in (462, 512, 562):
        ellipse(ex, 838, 24, 30, C("#fdf6e3"))
    sleepy_face(462, 838)
    sleepy_face(512, 838)
    sleepy_face(562, 838)
    line(600, 800, 616, 800, C("#9fc3e8"), width=3)
    line(616, 800, 600, 812, C("#9fc3e8"), width=3)
    line(600, 812, 616, 812, C("#9fc3e8"), width=3)
    line(622, 772, 636, 772, C("#9fc3e8"), width=3)
    line(636, 772, 622, 782, C("#9fc3e8"), width=3)
    line(622, 782, 636, 782, C("#9fc3e8"), width=3)

    # pickle jar, eyes peeking over the pickles
    rrect(748, 742, 856, 890, 12, C("#a9c98e"), alpha=210)
    rrect(748, 742, 856, 762, 12, C("#7d3c98"))
    for px, py in ((776, 800), (802, 830), (828, 798)):
        ellipse(px, py, 13, 30, C("#5b8c3e"))
    circle(786, 782, 7, C("#ffffff"))
    circle(786, 782, 3, DARK)
    circle(814, 782, 7, C("#ffffff"))
    circle(814, 782, 3, DARK)


# --------------------------------------------------------------------------
# PNG encoding (pure stdlib) and output.
# --------------------------------------------------------------------------

def png_chunk(ctype, data):
    chunk = ctype + data
    return (struct.pack(">I", len(data)) + chunk +
            struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF))


def encode_png(rgb_bytes, width, height):
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += rgb_bytes[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 6)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) +
            png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b""))


def downsample():
    """Average each 2x2 block of the render canvas into one pixel."""
    out = bytearray(SIZE * SIZE * 3)
    for oy in range(SIZE):
        r0 = (oy * 2) * W * 3
        r1 = (oy * 2 + 1) * W * 3
        o = oy * SIZE * 3
        for ox in range(SIZE):
            i = ox * 6
            j = o + ox * 3
            out[j] = (canvas[r0 + i] + canvas[r0 + i + 3] +
                      canvas[r1 + i] + canvas[r1 + i + 3]) >> 2
            out[j + 1] = (canvas[r0 + i + 1] + canvas[r0 + i + 4] +
                          canvas[r1 + i + 1] + canvas[r1 + i + 4]) >> 2
            out[j + 2] = (canvas[r0 + i + 2] + canvas[r0 + i + 5] +
                          canvas[r1 + i + 2] + canvas[r1 + i + 5]) >> 2
    return bytes(out)


def clear_output_dir(path):
    """Remove only the CONTENTS of the output dir, never the dir itself
    (the grader may run us with a root-owned output dir inside a sticky
    parent, where deleting the dir itself fails with EPERM)."""
    import shutil
    os.makedirs(path, exist_ok=True)
    for name in os.listdir(path):
        p = os.path.join(path, name)
        try:
            if os.path.islink(p) or not os.path.isdir(p):
                # regular file, symlink, fifo, socket, device, ...
                os.unlink(p)
            else:
                shutil.rmtree(p)
        except PermissionError:
            # A stale entry owned by someone else inside a non-writable
            # directory: try to make it removable (works when we own it),
            # otherwise leave it -- the gate only reads entry.png, so a
            # leftover junk directory must never fail the run.
            try:
                os.chmod(p, 0o700)
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p)
                else:
                    os.unlink(p)
            except OSError:
                print("warning: could not remove stale %s" % p)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    draw_scene()
    rgb = downsample()
    png = encode_png(rgb, SIZE, SIZE)

    clear_output_dir(out_dir)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(png)

    # Self-check the gate: whole PNG, <= 1 MiB, <= 1024x1024.
    with open(out_path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (SIZE, SIZE), "unexpected dimensions %dx%d" % (w, h)
    assert len(data) <= 1048576, "over 1 MiB: %d bytes" % len(data)
    print("wrote %s (%dx%d, %d bytes)" % (out_path, w, h, len(data)))


if __name__ == "__main__":
    main()
