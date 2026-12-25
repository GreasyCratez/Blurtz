"""Packs the frames Blender left in build/bake into the film strips in tools/chassis (checked in; the build reads those).

    python tools/pack.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

import panel_geom as G

SOFT = {"eye1": (14, 14, 6, 12), "eye2": (14, 14, 6, 12), "lure": (12, 12, 6, 8), "arma": (4, 14, 10, 10), "armb": (14, 4, 10, 10), "mouth": (10, 10, 8, 8),
        "bitsa": (8, 8, 3, 3), "bitsb": (8, 8, 3, 3)}
HERE = Path(__file__).resolve().parent
BAKE, OUT = HERE.parent / "build/bake", HERE / "chassis"


def knob(colour):
    sheet = np.asarray(Image.open(BAKE / ("knobs_%s.png" % colour)).convert("RGBA")).astype(np.float32)
    b, step, cols = G.KNOB_BOX, 130, 10
    yy, xx = np.mgrid[0:b, 0:b] - (b - 1) / 2.0
    edge = np.minimum(b / 2.0 - np.abs(xx), b / 2.0 - np.abs(yy))
    fade = np.clip((edge - 0.5) / 7.0, 0, 1)                     # a long shadow ends softly at the frame's edge
    out = np.zeros((b * G.KNOB_FRAMES, b, 4), np.uint8)
    for f in range(G.KNOB_FRAMES):
        x, y = (f % cols) * step + (step - b) // 2, (f // cols) * step + (step - b) // 2
        q = sheet[y:y + b, x:x + b].copy()
        q[..., 3] *= fade
        q[q[..., 3] < 3] = 0
        out[f * b:(f + 1) * b] = np.clip(np.round(q), 0, 255)
    Image.fromarray(out).save(OUT / ("knob_%s.png" % colour), optimize=True)


def patch(part):
    files = sorted(BAKE.glob(part + "_[0-9][0-9].png"))
    x0, y0, x1, y1 = G.PATCH[part]
    w, h = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    left, right, top, bottom = SOFT[part]                        # a limb's light reaches past its patch: let the edges melt into the plate
    a = np.clip(xx / left, 0, 1) * np.clip((w - xx) / right, 0, 1) * np.clip(yy / top, 0, 1) * np.clip((h - yy) / bottom, 0, 1)
    mask = Image.fromarray(np.uint8(np.round(255 * a * a * (3 - 2 * a))))
    out = Image.new("RGBA", (w, h * len(files)))
    for f, p in enumerate(files):
        im = Image.open(p).convert("RGB")
        assert im.size == (x1 - x0, y1 - y0), (p, im.size)
        im.putalpha(mask)
        out.paste(im, (0, f * h))
    out.save(OUT / ("live_%s.png" % part), optimize=True)
    return len(files)


for c in ("cream", "black", "red"):
    knob(c)
print("packed: 3 knobs,", ", ".join("%s %d" % (k, patch(k)) for k in G.PATCH))
# under the eyes' melting edges the plate must be clear water, not the resting eye: its upper part comes from the frame asleep
plate = Image.open(OUT / "plate_box.png").convert("RGB")
for part in ("eye1", "eye2"):
    x0, y0, x1, y1 = G.PATCH[part]
    cut = 249 - y0
    plate.paste(Image.open(BAKE / (part + "_00.png")).convert("RGB").crop((0, 0, x1 - x0, cut)), (x0, y0))
plate.save(OUT / "plate_box.png", optimize=True)
Image.open(BAKE / "plate_box_down.png").convert("RGB").save(OUT / "keys_down.png", optimize=True)
