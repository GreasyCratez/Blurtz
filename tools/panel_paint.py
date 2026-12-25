"""panel_paint.py - the silk-screen print on Blurtz's panel, one picture per page, drawn from code.

    python tools/panel_paint.py          writes tools/chassis/print_<page>.png (3 x screen pixels)

Black book-face print on pale silver blue: the Greasy.wtf mark and the BLURTZ wordmark, a ruled heading over every
Q-Link column, a full dial of fine marks round every knob, the names. Original lettering; no maker's marks but our own.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
PANEL = (226, 233, 237)
INK = (12, 13, 15)
SOFT = (52, 60, 67)
RULE = (104, 112, 119)
RED = (176, 32, 24)
OUT = os.path.join(HERE, "chassis")


def font(size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", "LinLibertine_RB_G.ttf"), int(round(size * S)))


def text(d, x, y, s, size, fill=INK, anchor="lm", track=0.0):
    """Text at screen pixel x, y; the middle is that of the capitals. Returns its width in screen pixels."""
    f = font(size)
    w = sum(f.getlength(c) for c in s) / S + track * (len(s) - 1)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    base = y * S - (f.getbbox("H", anchor="ls")[1]) / 2.0
    for c in s:
        d.text((cx * S, base), c, font=f, fill=fill, anchor="ls")
        cx += f.getlength(c) / S + track
    return w


def heading(d, x0, x1, title):
    """The title in the middle of a rule, like a chapter in an old book."""
    f = font(23)
    w = sum(f.getlength(c) for c in title) / S + 2.6 * (len(title) - 1)
    mid, y = (x0 + x1) / 2.0, 79
    text(d, mid, y, title, 23, INK, "mm", 2.6)
    for a, b in ((x0 + 4, mid - w / 2 - 12), (mid + w / 2 + 12, x1 - 4)):
        if b - a > 6:
            d.line([a * S, y * S, b * S, y * S], fill=INK, width=int(1.5 * S))


def dial(d, x, y, bipolar, choices=0):
    """31 marks round a knob, every fifth longer; a list has one bold mark a choice. The panel is seen at a tilt."""
    r0, r1 = G.DIAL
    n = choices if choices else 31
    if choices:                                            # a thin arc ties the few marks together
        d.arc([(x - r0) * S, (y - r0 * G.CT) * S, (x + r0) * S, (y + r0 * G.CT) * S], 135, 45, fill=INK, width=int(1.3 * S))
    for i in range(n):
        a = math.radians(-G.SWEEP / 2 + G.SWEEP * i / (n - 1))
        major = bool(choices) or i % 5 == 0
        ra, rb = r0 + (0 if major else 2.5), r1 + (0.5 if major else -1.5)
        zero = bipolar and not choices and i == 15
        p = [(x + q * math.sin(a), y - q * math.cos(a) * G.CT) for q in (ra, rb + (2 if zero else 0))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=RED if zero else INK,
               width=int((3.0 if zero else 2.3 if major else 1.2) * S))


def header(im, d, page):
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, INK)
    x = 184 + text(d, 184, G.HEADER_Y, "BLURTZ", 41, INK, "lm", 5.0) + 22
    d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=RULE, width=int(1.4 * S))
    text(d, x + 20, G.HEADER_Y + 1, G.SUBTITLE[page], 24, SOFT, "lm", 0.3)
    text(d, G.W - 76, G.HEADER_Y, page, 25, INK, "rm", 3.4)


def paint(page):
    im = Image.new("RGB", (G.W * S, G.H * S), PANEL)
    d = ImageDraw.Draw(im)
    header(im, d, page)
    if page == "BOX":
        heading(d, 44, 404, "POKE IT")
    cols = G.columns(page)
    for n, (caption, (x0, y0, x1, y1), col) in enumerate(cols):
        heading(d, x0, x1, G.HEAD.get(caption, caption))
        if n or page == "BOX":
            x = x0 - G.columns_x(page)[2] / 2.0
            d.line([x * S, 98 * S, x * S, 612 * S], fill=(158, 167, 173), width=int(1.2 * S))
    for i, cell in G.cells(page):
        p = G.parts(cell)
        par = panel.params[i]
        dial(d, p["knob"][0], p["knob"][1], par[3] < 0 and par[3] == -par[4], len(par[7]) if par[6] == "choice" else 0)
        text(d, p["name"][0], p["name"][1], G.short(i), 23, RED if G.cap(i) == 2 else INK, "lm", 0.6)
        w = sum(font(23).getlength(c) for c in G.short(i)) / S + 0.6 * (len(G.short(i)) - 1)
        room = cell[2] - p["name"][0]
        if w > room:
            print("print: %s is %d px too wide" % (G.short(i), w - room))
    im.save(os.path.join(OUT, "print_%s.png" % page.lower()))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for page in G.PAGES:
        paint(page)
    print("print: %d pages" % len(G.PAGES))
