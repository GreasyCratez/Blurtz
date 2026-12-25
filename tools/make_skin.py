"""Blurtz skin: the live parts on top of the rendered instrument.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview

The pages are 3D plates baked once with Blender (tools/panel_paint.py, tools/render_plates.py, tools/pack.py ->
tools/chassis/, checked in). This script needs only Pillow + NumPy and writes skins/ (TUI.json, Q-Links.json, PNGs):

  knobs      chicken-head knobs as whole film strips, their shadow included: cream turns, black chooses, red is LOOP
  read-outs  the plate holds the glass; the live value is a Label on it
  the tank   BOX: film strips on the display parameters. How high an eye stands is where its peak is, the lights on
             the belly are the last four bits of the two registers, the arms are the two triangle waves, the feeler is
             the held voltage, the mouth is the level
  a finger   an XYPad over the tank pokes the creature: X bends the rates, Y the peaks (ResetOnGestureEnd)
  two keys   MUTATE and BACK; the engine lets them go again

Five function keys, every page in vertical Q-Link columns (top knob = top control); the page lists and the parameter
order come from tools/panel.py, every position from tools/panel_geom.py.
"""
import argparse, json, math, os, sys
from pathlib import Path
from PIL import Image, ImageDraw
here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import Obj, obj, entry, component_definition as comp, action, knob_filmstrip_data, overlay_component, \
    knob_overlay_data, dump_json
import art, panel, gc_mark                    # gc_mark: the Greasy.wtf mark is printed by panel_paint.py
import panel_geom as G

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)
P = json.loads(args.params.read_text())["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), "panel.py and the build disagree"
ID = panel.ID
CHASSIS = here / "chassis"
KNOB_BOX, KNOB_FRAMES = G.KNOB_BOX, G.KNOB_FRAMES      # the whole knob is the drag area
VALUE_SIZE = 27
# what the previews show for the live picture: wide awake
SHOW = {ID[k]: v for k, v in dict(eye1=13 / 23.0, eye2=20 / 23.0, arma=0.85, armb=0.25, armh=0.75, mouth=6 / 9.0, bitsa=5 / 15.0, bitsb=6 / 15.0).items()}
CAPS = ("knob_cream.png", "knob_black.png", "knob_red.png")


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff191614")}
tabs, links, touch = [], [], []
ACTS = [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "knob overlay"),
        action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return name


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h))


def value_label(col, size, just="left"):
    return obj(("version", 1), ("textStyle", obj(("version", 1), ("font", obj(("version", 1), ("name", "Titillium Web"),
               ("style", "SemiBold"), ("height", float(size)))), ("colour", argb(col)),
               ("justification", just + " verticallyCentred"), ("case", "Original"))), ("type", "Value"), ("handleName", "Data"))


def focus(w, h, col):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "10ffffff"), ("outlineColour", argb(col)),
                 ("backgroundInset", 1.), ("outlineThickness", 2.)), rect(0, 0, w, h), "No", "Show", "WhenFocussed")


def film(file, frames, animated=False):
    pairs = [("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", frames), ("handleName", "Data")]
    if animated:
        pairs.append(("animated", True))
    return Obj(pairs)


def picture(name, file, frames, i, x, y):
    """A film strip that shows a parameter (no touch)."""
    im = assets[file]
    w, h = im.width, im.height // frames
    kids.append(entry(name, "Image", film(file, frames), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
    fg.alpha_composite(frame_of(file, frames, norm(i)).convert("RGBA"), (int(x), int(y)))


def loop(name, file, frames, x, y, tick=0):
    """A film strip that runs by itself. It still needs a valid handle to be drawn: parameter 0 is always there."""
    im = assets[file]
    w, h = im.width, im.height // frames
    kids.append(entry(name, "Image", film(file, frames, True), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(0))]))
    fg.alpha_composite(im.crop((0, (tick % frames) * h, w, (tick % frames + 1) * h)), (int(x), int(y)))


def still(name, file, x, y):
    im = assets[file]
    kids.append(entry(name, "Image", obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", file)),
                      rect(x, y, im.width, im.height), "No", "Show", "Always"))
    fg.alpha_composite(im, (int(x), int(y)))


def chassis(name):
    return asset(name, lambda: Image.open(CHASSIS / name))


P_CHOICES = {p["display"]: p["choices"] for p in P if p["choices"]}


def live_text(x, y, w, h, s, size, col):
    """Preview only: roughly what the MPC's own value label will show."""
    f = art.font(int(round(size * .72)), "bold")
    ImageDraw.Draw(fg).text((x + w / 2, y + h / 2), s, font=f, fill=col, anchor="mm")
    for wide in [s] + (P_CHOICES.get(s) or []):
        assert f.getlength(wide) <= w, "%s is too wide for its glass" % wide


def cell(i, q):
    """One knob with its live value: the whole cell selects its Q-Link column, the knob's own box turns it."""
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    p = G.parts(q)
    kx, ky = p["knob"]
    wx0, wy0, wx1, wy1 = p["window"]
    file = chassis(CAPS[G.cap(i)])
    text_w = wx1 - wx0 - 6
    key_ = "cell %d %d" % (w, G.cap(i))
    if key_ not in defs:
        defs[key_] = comp(ACTS, [focus(w, h, (200, 60, 30)),
                                 entry("knob", "Knob", knob_filmstrip_data(file, KNOB_FRAMES),
                                       rect(kx - x0 - KNOB_BOX / 2, ky - y0 - KNOB_BOX / 2, KNOB_BOX, KNOB_BOX), "No", "Show", "Always"),
                                 entry("value", "Label", value_label(art.WARM, VALUE_SIZE, "horizontallyCentred"), rect(wx0 - x0 + 3, wy0 - y0, text_w, wy1 - wy0),
                                       "No", "Show", "Always")], "00000000")
    kids.append(entry(P[i]["name"], key_, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always",
                      remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    live_text(wx0 + 3, wy0, text_w, wy1 - wy0, P[i]["display"], VALUE_SIZE, art.WARM)
    fg.alpha_composite(frame_of(file, KNOB_FRAMES, norm(i)).convert("RGBA"), (int(kx - KNOB_BOX / 2), int(ky - KNOB_BOX / 2)))


# ---- page plumbing -------------------------------------------------------------------------------------------
def begin(name):
    global bg, fg, kids
    bg = Image.open(CHASSIS / ("plate_%s.png" % name.lower())).convert("RGBA")
    assert bg.size == (G.W, G.H)
    fg = Image.new("RGBA", bg.size)
    kids = []


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, groups, boxes):
    num = len(tabs)
    _, key, sub = panel.TABS[num]
    assert panel.TABS[num][0] == name
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", key), ("fnKeySubIndex", sub),
                    ("componentDefinition", comp([], kids, "ffb8c0c5", bg_image=file)), ("qlinkBoundsData", boxes)))
    links.append(obj(("Tab", key + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy(); im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=(60, 200, 110), width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, name)))


def tank():
    """The creature's live parts, the bubbles, the front glass, the finger pad and the two keys."""
    for part, pid, frames in (("lure", "armh", panel.ARM), ("eye1", "eye1", panel.EYE), ("eye2", "eye2", panel.EYE), ("arma", "arma", panel.ARM),
                              ("armb", "armb", panel.ARM), ("mouth", "mouth", panel.MOUTH), ("bitsa", "bitsa", panel.BITS), ("bitsb", "bitsb", panel.BITS)):
        picture(part, chassis("live_%s.png" % part), frames, ID[pid], *G.PATCH[part][:2])
    x0, y0, x1, y1 = G.TANK
    for n, x in enumerate((74, 340)):
        h = 350 if n else 300
        loop("bubbles %d" % (n + 1), asset("bubbles_%d.png" % (n + 1), lambda: art.bubbles(5 + n, h)), art.BUBBLE_FRAMES, x, y1 - h - 20, 9)
    still("front glass", asset("front_glass.png", art.front_glass), x0, y0)
    clear = asset("clear.png", lambda: Image.new("RGBA", (8, 8), (0, 0, 0, 0)))
    up = "ResetOnGestureEnd/"
    kids.append(entry("poke", "XYPad", obj(("version", 1), ("xPositionHandle", up + handle(ID["pokex"])), ("yPositionHandle", up + handle(ID["pokey"])), ("image", clear)),
                      rect(x0, y0, x1 - x0, y1 - y0), "No", "Show", "Always"))
    touch.append((len(tabs), "poke", x0, y0, x1 - x0, y1 - y0))
    down = Image.open(CHASSIS / "keys_down.png")
    for pid, (kx0, ky0, kx1, ky1) in G.KEYS.items():
        w, h = kx1 - kx0, ky1 - ky0
        off, on = asset(pid + "_off.png", lambda: art.key(bg, pid, False)), asset(pid + "_on.png", lambda: art.key(down, pid, True))
        data = obj(("version", 2), ("onImage", on), ("offImage", off), ("buttonId", 1), ("numButtonsInGroup", 1), ("handleName", "Data"), ("gestureBehaviour", "Instant"))
        defs[pid] = comp([], [entry("button", "Button", data, rect(0, 0, w, h), "No", "Show", "Always")], "00000000")
        kids.append(entry(P[ID[pid]]["name"], pid, obj(("version", 1), ("handleName", "Data")), rect(kx0, ky0, w, h), "Yes", "Hide", "Always",
                          remap=[("Data", handle(ID[pid]))]))
        touch.append((len(tabs), P[ID[pid]]["name"], kx0, ky0, w, h))
        fg.alpha_composite(assets[off].convert("RGBA"), (kx0, ky0))


def page(name):
    begin(name)
    if name == "BOX":
        tank()
    groups, boxes = [], []
    for caption, (fx0, fy0, fx1, fy1), col in G.columns(name):
        for i, q in col:
            cell(i, q)
        groups.append([i for i, _ in col])
        boxes.append(rect(fx0 + 3, G.ROW0 - 3, fx1 - fx0 - 6, G.PITCH * (len(col) - 1) + G.CELL_H + 6))
    finish(name, groups, boxes)


for name in G.PAGES:
    page(name)
art.tile_art().save(args.params.parent / "tile_art.png")

# The 16 knobs in the MPC's Program mode: the box itself.
PROGRAM_MODE = [[panel.params[i][0] for i in ids] for _, ids in panel.pages["BOX"]]

# ---- checks ---------------------------------------------------------------------------------------------------
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah = touch[a]; tb, nb, bx, by, bw, bh = touch[b]
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))
placed = {n for _, n, *_ in touch}
missing = [p[1] for p in panel.params[:panel.SOUND] if p[1] not in placed and p[0] not in ("pokex", "pokey")]
assert not missing, "not on any page: %s" % missing
assert len(tabs) == len(panel.TABS)

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, film strips and pictures unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, len(tabs) * 1280 * 628 * 4 / 1e6))
strings = [obj(("key", handle(p["index"])), ("value", p["choices"])) for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(("version", 1), ("componentDefinitions", obj(("version", 2), ("importFiles", []), ("localComponentDefinitions",
          [obj(("key", k), ("value", v)) for k, v in defs.items()]))), ("replacementStrings", strings), ("info", info), ("tabs", tabs))
q = obj(("version", 4), ("info", info), ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
        ("Program Mode Q-Links", qmap([[ID[k] for k in col] for col in PROGRAM_MODE])))
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf8")
