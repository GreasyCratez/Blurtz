"""One ordered contract for Blurtz: the parameter list (order and ids are permanent once released), which page and
Q-Link column each parameter is on, and src/bl_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/bl_params.h and refreshes plugin.json
"""
import json, pathlib

VERSION = "0.1.0"
UID = "Blrz"
DESCRIPTION = ("Chaos synthesizer. Two oscillators feed two short shift registers, each clocked by one oscillator and "
               "fed by the other; the stepped voltages that fall out bend the oscillators and a pair of resonant "
               "peaks, so the box writes its own bubbling rhythms and melodies. Adds what an MPC wants: clocks that "
               "lock to the tempo, scales for the rates and the peaks, a Loop knob that holds a phrase you like, "
               "repeatable seeds, a pluck gate, a sub, up to three boxes at once, echo and reverb.")
root = pathlib.Path(__file__).resolve().parents[1]

GRID = ["1 Bar", "1/2", "1/4", "1/8", "1/8 T", "1/16", "1/16 T", "1/32"]
CLOCKS = ["Wild"] + GRID
HCLOCKS = ["Wild", "Step A", "Step B"] + GRID
STEPS = ["Leaping", "Falling", "Wide"]
ONOFF = ["Off", "On"]
HSRC = ["Rungs", "Wave B", "Noise"]
SCALES = ["Off", "Chromatic", "Major", "Minor", "Dorian", "Phrygian", "Harm Min", "Maj Pent", "Min Pent", "Blues",
          "Whole", "Fifths", "Octaves"]
ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALETO = ["Both", "Rates", "Peaks"]
RESTART = ["Free", "Key"]
MODES = ["Twin", "Sum", "Chain"]
SRC2 = ["Noise", "Wave A", "Wave B", "A x B", "Rungs", "Crackle"]
GFROM = ["Step A", "Step B", "Hold", "Bit A", "Bit B", "Bits A+B"]
SUBFROM = ["Rate A", "Rate B", "Peak 1", "Peak 2", "Key"]
PLAYS = ["Keys", "Latch", "MPC Play", "Always"]
SWARMS = ["One", "Two", "Three"]
DIVS = ["1/16", "1/8 T", "1/8", "1/8 D", "1/4", "1/4 D", "1/2"]

pages = {}      # page -> list of columns, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, decimals)


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def add(id, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=0):
    slots.append(len(params))
    params.append((id, name, val, lo, hi, unit, kind, choices, dec))


def bi(id, name, val):
    add(id, name, val, -100, 100)


def choice(id, name, opts, index=0):
    add(id, name, index, 0, len(opts) - 1, "", "choice", opts)


def whole(id, name, val, lo, hi, unit=""):
    add(id, name, val, lo, hi, unit, "int")


# Parameter 0 is the master volume: the MPC nudges parameter 0 on every load. It is drawn on the FX page (OUT).
page("FX")
col("OUT")
add("volume", "Volume", -6, -40, 6, "dB", dec=1)
out = slots

# The box itself: one Q-Link column per strip. Rows 1-3 are the original idea's twelve knobs, row 4 is ours.
page("BOX")
col("SOURCE A")
add("ratea", "Rate A", 3.2, 0.02, 8000, "Hz", "log", dec=2)
bi("runga", "Rung to A", 45)
bi("holda", "Hold to A", 20)
add("crossa", "B to A", 0)
col("SOURCE B")
add("rateb", "Rate B", 7.5, 0.02, 8000, "Hz", "log", dec=2)
bi("rungb", "Rung to B", 45)
bi("holdb", "Hold to B", 0)
add("crossb", "A to B", 0)
col("PEAK 1")
add("peak1", "Peak 1", 320, 20, 12000, "Hz", "log")
bi("rung1", "Rung to Peak 1", 60)
bi("spread", "Hold to Peaks", 35)
add("reso", "Resonance", 72)
col("PEAK 2")
add("peak2", "Peak 2", 900, 20, 12000, "Hz", "log")
bi("rung2", "Rung to Peak 2", 60)
add("mix", "Source Mix", 100)
add("loop", "Loop", 0)

page("BRAIN")
col("CLOCKS")
choice("clocka", "Clock A", CLOCKS, 0)
choice("clockb", "Clock B", CLOCKS, 0)
choice("clockh", "Hold Clock", HCLOCKS, 0)
add("swing", "Swing", 0)
col("MEMORY")
whole("length", "Length", 4, 3, 16)
choice("steps", "Steps", STEPS, 0)
choice("twist", "Twist", ONOFF, 1)
choice("holdsrc", "Hold Source", HSRC, 0)
col("SCALE")
choice("scale", "Scale", SCALES, 0)
choice("root", "Root", ROOTS, 0)
choice("scaleto", "Scale To", SCALETO, 0)
add("smooth", "Smooth", 0, 0, 500, "ms")
col("CHANCE")
whole("seed", "Seed", 1, 1, 99)
choice("restart", "Restart", RESTART, 0)
add("chaos", "Chaos", 100, 0, 200)
add("drift", "Drift", 15)

page("PEAKS")
col("TWIN PEAKS")
choice("mode", "Mode", MODES, 0)
bi("balance", "Balance", 0)
add("grit", "Grit", 15)
add("bite", "Bite", 20)
col("SOURCE")
choice("src2", "Source 2", SRC2, 0)
bi("bias", "Bias", 0)
add("edge", "Edge", 0)
add("howl", "Howl", 0)
col("GATE")
add("pluck", "Pluck", 0)
add("pdecay", "Pluck Decay", 220, 10, 4000, "ms", "log")
choice("pfrom", "Pluck From", GFROM, 0)
add("ptone", "Pluck Tone", 50)
col("SUB")
add("sub", "Sub", 0)
choice("subfrom", "Sub From", SUBFROM, 2)
add("subshape", "Sub Shape", 20)
add("subgate", "Sub Pluck", 100)

page("PLAY")
col("KEYS")
choice("play", "Play", PLAYS, 0)
add("attack", "Attack", 4, 1, 8000, "ms", "log")
add("release", "Release", 300, 5, 12000, "ms", "log")
add("velocity", "Velocity", 40)
col("TRACKING")
add("trackrate", "Track Rates", 100)
add("trackpeak", "Track Peaks", 100)
add("glide", "Glide", 0, 0, 2000, "ms")
whole("bend", "Bend", 12, 1, 24, "st")
col("HANDS")
bi("handrate", "Poke Rates", 50)
bi("handpeak", "Poke Peaks", 60)
add("wheel", "Wheel Chaos", 60)
bi("press", "Press Peaks", 30)
col("SWARM")
choice("swarm", "Swarm", SWARMS, 0)
add("differ", "Differ", 30)
add("width", "Width", 60)
add("tune", "Tune", 0, -24, 24, "st", dec=1)

page("FX")
col("CHORUS")
add("chorus", "Chorus", 0)
add("chrate", "Chorus Rate", 0.5, 0.05, 8, "Hz", "log", dec=2)
add("chdepth", "Chorus Depth", 50)
add("drive", "Drive", 0)
col("ECHO")
add("dmix", "Echo", 12)
choice("dtime", "Echo Time", DIVS, 3)
add("dfb", "Echo Repeat", 40, 0, 95)
add("dtone", "Echo Tone", 60)
col("SPACE")
add("rmix", "Space", 18)
add("rsize", "Space Size", 55)
add("rdamp", "Space Damp", 40)
add("rmod", "Space Mod", 30)
slots = out
add("low", "Low", 0, -12, 12, "dB", dec=1)
add("high", "High", 0, -12, 12, "dB", dec=1)
add("sidew", "Stereo", 100, 0, 200)
pages["FX"] = pages["FX"][1:] + [("OUT", out[1:] + out[:1])]    # on screen OUT is last, with Volume at the bottom

# Touch only: the poke pad over the creature (springs back to 0) and the two one-shot keys under it.
page("TOUCH")
col("TOUCH")
bi("pokex", "Poke X", 0)
bi("pokey", "Poke Y", 0)
choice("mutate", "Mutate", ONOFF, 0)
choice("undo", "Back", ONOFF, 0)

# Display parameters, appended after the sound: what the creature does. Not on a Q-Link, not automatable, no text.
BITS, EYE, MOUTH, ARM = 16, 24, 10, 16          # film-strip frames
page("LIVE")
col("LIVE")
for _id, _name in (("bitsa", "Bits A"), ("bitsb", "Bits B"), ("eye1", "Eye 1"), ("eye2", "Eye 2"), ("mouth", "Mouth"),
                   ("arma", "Arm A"), ("armb", "Arm B"), ("armh", "Arm H")):
    add(_id, _name, 0, 0, 1, "")

ID = {p[0]: i for i, p in enumerate(params)}
KNOBS = ID["pokex"]      # parameters with a knob
SOUND = ID["bitsa"]      # everything before the display parameters
TABS = [("BOX", 0, 0), ("BRAIN", 1, 0), ("PEAKS", 2, 0), ("PLAY", 3, 0), ("FX", 4, 0)]       # (page, key, sub-tab)


def generate():
    path = root / "plugin.json"
    p = json.loads(path.read_text())
    p.update(name="Blurtz", version=VERSION, uid=UID, url="https://greasy.wtf/cratez", description=DESCRIPTION,
             file32="VST/blurtz-arm32.so", file64="VST/blurtz-arm64.so")
    path.write_text(json.dumps(p, indent=2) + "\n")
    enum = ", ".join("k" + a[0] for a in params)
    counts = ("constexpr int kKnobs = k%s, kSound = k%s, kLive = %d, kBitF = %d, kEyeF = %d, kMouthF = %d, kArmF = %d;" %
              (params[KNOBS][0], params[SOUND][0], len(params) - SOUND, BITS, EYE, MOUTH, ARM))
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once",
           '#include "mpc_plugin.h"', "namespace bl {", "enum Param { " + enum + ", Count };", counts,
           "inline mpc::Param descriptor(int i) {", "    switch (i) {"]
    for i, (id, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        a = '%s,%s,%s,""' % (lo, hi, v)                    # no unit label: hosts that show one would print the unit twice
        if k in ("float", "log"):
            a += ",%d" % dec
        if k == "choice":
            a = "{" + ",".join(json.dumps(t) for t in c) + "}," + str(v)
        src.append('    case %d: return mpc::%sParam("%s","%s",%s);' % (i, k, id, name, a))
    units = ", ".join('"%s"' % p[5] for p in params)
    src += ["    default: return {};", "    }", "}", "inline const char* unitOf(int i) {          // Blurtz::formatValue writes it into the text",
            "    static const char* const u[Count] = {" + units + "};", "    return u[i];", "}", "}"]
    (root / "src/bl_params.h").write_text("\n".join(src) + "\n")
    print("panel: %d parameters (%d knobs + %d touch + %d display), %d pages" %
          (len(params), KNOBS, SOUND - KNOBS, len(params) - SOUND, len(TABS)))


if __name__ == "__main__":
    generate()
