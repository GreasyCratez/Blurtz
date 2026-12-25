"""Blurtz artwork that is not rendered: the tank's front glass, the bubbles, the lettering on the two keys and the Sounds
mode tile's background (Pillow + NumPy). The rest is tools/panel_paint.py + tools/render_plates.py + tools/pack.py."""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panel_geom as G

HERE = Path(__file__).resolve().parent
WARM = (255, 240, 212)            # live values
INK = (30, 26, 20)
BUBBLE_FRAMES, BUBBLE_W = 24, 30


@lru_cache(None)
def font(size, kind="serif"):
    return ImageFont.truetype(str(HERE / "fonts" / {"serif": "LinLibertine_RB_G.ttf", "bold": "TitilliumWeb-Bold.ttf", "black": "TitilliumWeb-Black.ttf"}[kind]), size)


def spaced(d, x, y, s, f, fill, track):
    """Capitals centred on x, y with some air between them."""
    w = sum(f.getlength(c) for c in s) + track * (len(s) - 1)
    cx, base = x - w / 2, y - f.getbbox("H", anchor="ls")[1] / 2
    for c in s:
        d.text((cx, base), c, font=f, fill=fill, anchor="ls")
        cx += f.getlength(c) + track


def key(plate, name, down):
    """A key cut out of a plate, with its word printed on the cap."""
    x0, y0, x1, y1 = G.KEYS[name]
    px, py = (G.KEY_PATCH[0], G.KEY_PATCH[1]) if down else (0, 0)
    s = 3
    im = plate.crop((x0 - px, y0 - py, x1 - px, y1 - py)).convert("RGB").resize(((x1 - x0) * s, (y1 - y0) * s), Image.LANCZOS)
    dy = 0 if down else -1.5
    spaced(ImageDraw.Draw(im), (x1 - x0) * s / 2, ((y1 - y0) / 2 + dy) * s, G.KEY_TEXT[name], font(26 * s), INK, 2.4 * s)
    return im.resize((x1 - x0, y1 - y0), Image.LANCZOS)


def front_glass():
    """What the tank's front glass adds: a soft slanted reflection and the rim's shade along the top and the sides."""
    x0, y0, x1, y1 = G.TANK
    w, h = x1 - x0, y1 - y0
    s = 2
    shine = Image.new("L", (w * s, h * s))
    d = ImageDraw.Draw(shine)
    for a, b, k in ((26, 74, 26), (88, 104, 18)):
        d.polygon([((a + 70) * s, 0), ((b + 70) * s, 0), ((b - 96) * s, h * s), ((a - 96) * s, h * s)], fill=k)
    shine = np.asarray(shine.filter(ImageFilter.GaussianBlur(3)).resize((w, h), Image.LANCZOS)).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shine *= np.clip(1.25 - yy / h * 1.3, 0, 1)
    shade = 90 * np.exp(-yy / 9) + 46 * np.exp(-xx / 7) + 46 * np.exp(-(w - 1 - xx) / 7) + 30 * np.exp(-(h - 1 - yy) / 7)
    a = shine + shade
    rgb = (255 * shine / np.maximum(a, 1e-3))[..., None].repeat(3, 2)
    mask = Image.new("L", (w * 4, h * 4))
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=G.TANK_R * 4, fill=255)
    m = np.asarray(mask.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    return Image.fromarray(np.clip(np.dstack([rgb, np.clip(a, 0, 200) * m]), 0, 255).astype(np.uint8))


def bubbles(seed, h):
    """A loop of bubbles that rise, wobble and grow a little; small, so it costs nothing to keep running."""
    rnd = random.Random(seed)
    w, s = BUBBLE_W, 4
    some = [(rnd.uniform(9, w - 9), k / 4.0 + rnd.uniform(-0.06, 0.06), rnd.uniform(2.2, 4.6), rnd.uniform(0, 6)) for k in range(4)]
    out = Image.new("RGBA", (w, h * BUBBLE_FRAMES))
    for f in range(BUBBLE_FRAMES):
        im = Image.new("RGBA", (w * s, h * s))
        d = ImageDraw.Draw(im)
        for x, p, r, ph in some:
            u = (p + f / BUBBLE_FRAMES) % 1.0
            y = (h - 8) * (1 - u) + 4
            q = r * (0.75 + 0.5 * u)
            cx = x + 3.0 * math.sin(ph + 2 * math.pi * 2 * u)
            k = min(1.0, u * 8, (1 - u) * 8)
            box = [(cx - q) * s, (y - q) * s, (cx + q) * s, (y + q) * s]
            d.ellipse(box, fill=(190, 240, 244, int(46 * k)), outline=(214, 250, 250, int(170 * k)), width=int(0.9 * s))
            d.ellipse([(cx - q * 0.55) * s, (y - q * 0.6) * s, (cx - q * 0.05) * s, (y - q * 0.15) * s], fill=(255, 255, 255, int(220 * k)))
        out.paste(im.resize((w, h), Image.LANCZOS), (0, f * h))
    return out


def tile_art(w=810, h=330):
    """The two eyes looking in from the sides of the tile, room for the name between them (rendered)."""
    return Image.open(HERE / "chassis/tile.png").convert("RGB").resize((w, h), Image.LANCZOS)
