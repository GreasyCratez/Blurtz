"""panel_geom.py - where everything sits on Blurtz's five pages, in final screen pixels (1280 x 628).

The print painter (panel_paint.py), the Blender bake (render_plates.py) and the skin (make_skin.py) all read this one
file, so the art, the hardware and the touch areas cannot drift apart. It needs only panel.py (the parameter contract).

The bake's camera is orthographic and tilted TILT degrees, so a rectangle on the panel stays a rectangle on the screen
and a point of the panel's top lands exactly where it is written here. Only things that stand up shift upwards, by
height * sin(TILT) * PPU pixels.

The instrument: a pale silver-blue panel between two light beech cheeks, black book-face print, cream chicken-head
knobs on round dials (black ones choose from a list, the red one is LOOP), a small dark read-out beside every knob.
BOX has a water tank on the left: what lives in it shows what the circuit is doing, and can be poked.
"""
import math

import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))    # a circle on the panel is this much flatter on the screen
PANEL_Z = 0.42                    # top of the panel over the chassis
CHEEK = 36                        # each wooden cheek, in screen pixels
SWEEP = 270.0                     # a knob's travel in degrees, centred on 12 o'clock
KNOB_BOX, KNOB_FRAMES = 84, 97    # the knob film strips (one a colour), under 8192 px tall
DIAL = (37, 45)                   # inner and outer radius of a dial's marks

HEADER_Y = 32                     # centre line of the header print
COL_TOP, COL_BOT = 64, 620
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42                        # a read-out's glass


def columns_x(page):
    """(x of the first column, column width, gap)."""
    return (412, 202, 6) if page == "BOX" else (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 4, ROW0 + PITCH * r, x + w - 4, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    """Where a cell's parts are: knob centre on the panel, the name's left-middle point, the read-out's glass."""
    x0, y0, x1, y1 = cell
    wide = x1 - x0 > 220
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + (106 if wide else 101), y0 + 36),
                window=(x0 + (106 if wide else 101), y0 + 54, x1 - (12 if wide else 5), y0 + 54 + WIN_H))


# ---- the tank (BOX): what is live in it is drawn as patches that touch but never overlap -------------------------------
TANK = (60, 104, 388, 500)        # the glass
TANK_R, RIM = 26, 14              # its corner radius, the rim round it
TANK_DEEP = 1.5
BODY = (224, 396)                 # the creature's middle
EYE_X = (152, 296)
EYE_Y = (282, 146)                # an eye asleep, an eye at the top of its peak
PATCH = {"eye1": (112, 108, 192, 316), "lure": (192, 108, 256, 316), "eye2": (256, 108, 336, 316),
         "arma": (62, 318, 138, 482), "armb": (310, 318, 386, 482), "mouth": (168, 326, 280, 402),
         "bitsa": (160, 406, 288, 430), "bitsb": (160, 432, 288, 456)}
BIT_X = [176 + 32 * i for i in range(4)]          # oldest bit left, newest right
BIT_Y = (418, 444)
KEYS = {"mutate": (62, 532, 218, 600), "undo": (230, 532, 386, 600)}
KEY_PATCH = (56, 526, 392, 608)
KEY_TEXT = {"mutate": "MUTATE", "undo": "BACK"}

SUBTITLE = {
    "BOX": "it never says the same thing twice",
    "BRAIN": "clocks, memory, scales and chance",
    "PEAKS": "the resonator, what feeds it, the gate and the sub",
    "PLAY": "keys, tracking, hands and the swarm",
    "FX": "effects and output",
}
HEAD = {"SOURCE A": "SOURCE A", "SOURCE B": "SOURCE B", "PEAK 1": "PEAK 1", "PEAK 2": "PEAK 2"}
NAMES = {"ratea": "RATE", "rateb": "RATE", "runga": "RUNG", "rungb": "RUNG", "holda": "HOLD", "holdb": "HOLD", "crossa": "FROM B",
         "crossb": "FROM A", "peak1": "PITCH", "peak2": "PITCH", "rung1": "RUNG", "rung2": "RUNG", "spread": "HOLD",
         "reso": "RING", "mix": "MIX", "loop": "LOOP", "pluck": "AMOUNT", "pdecay": "DECAY", "pfrom": "FROM", "ptone": "TONE",
         "sub": "LEVEL", "subfrom": "FROM", "subshape": "SHAPE", "subgate": "PLUCK", "trackrate": "RATES", "trackpeak": "PEAKS",
         "chorus": "AMOUNT", "chrate": "RATE", "chdepth": "DEPTH", "dmix": "AMOUNT", "dtime": "TIME", "dfb": "REPEAT", "dtone": "TONE",
         "rmix": "AMOUNT", "rsize": "SIZE", "rdamp": "DAMP", "rmod": "MOVEMENT", "src2": "SOURCE 2"}
PAGES = [t[0] for t in panel.TABS]


def short(i):
    """A cell's printed name leaves out the column's own word."""
    return NAMES.get(panel.params[i][0], panel.params[i][1].upper())


def cap(i):
    """Which knob: 0 cream (turns), 1 black (chooses from a list), 2 red (LOOP)."""
    return 2 if panel.params[i][0] == "loop" else 1 if panel.params[i][6] == "choice" else 0


def columns(page):
    """[(caption, frame rectangle, [(parameter index, cell rectangle)])] for a page's Q-Link columns."""
    x0, w, gap = columns_x(page)
    out = []
    for c, (caption, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * c
        out.append((caption, (x, COL_TOP, x + w, COL_BOT), [(i, cell_rect(page, c, r)) for r, i in enumerate(ids)]))
    return out


def cells(page):
    """Every knob cell of a page: (parameter index, cell rectangle)."""
    return [q for _, _, col in columns(page) for q in col]
