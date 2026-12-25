"""Blurtz's factory programs -> src/bl_bank.h.   python tools/bank.py [--level]

--level reads build/levels.txt (written by tests/probe.cpp) and corrects each program's Volume by one step towards the
target loudness; the result is kept in tools/bank_levels.json.
"""
import json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import panel
root = pathlib.Path(__file__).resolve().parents[1]
TARGET_DB, PEAK_MAX = -18.0, 0.80
PROGRAMS = []


def prog(name, **v):
    out = {}
    for k, x in v.items():
        par = panel.params[panel.ID[k]]
        out[k] = par[7].index(x) if isinstance(x, str) else x
    PROGRAMS.append((name, out))


exec((pathlib.Path(__file__).resolve().parent / "programs.py").read_text())


def main():
    levels_file = root / "tools/bank_levels.json"
    levels = json.loads(levels_file.read_text()) if levels_file.exists() else {}
    if "--level" in sys.argv:
        for path in sorted((root / "build").glob("levels*.txt")):
            for line in path.read_text().splitlines():
                parts = line.split("\t")
                if len(parts) < 4 or parts[0] != "LEVEL":
                    continue
                name, rms, peak = parts[1], float(parts[2]), float(parts[3])
                now = levels.get(name, panel.params[0][2])
                step = min(TARGET_DB - rms, 20 * math.log10(PEAK_MAX / max(peak, 1e-6)))
                levels[name] = round(max(-30.0, min(5.0, now + step)), 1)
        levels_file.write_text(json.dumps(levels, indent=1) + "\n")
    names = [n for n, _ in PROGRAMS]
    assert len(set(names)) == len(names)
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "bl_params.h"', "namespace bl {",
           "struct BankValue { int id; float value; };", "struct BankProgram { const char* name; int count; BankValue values[84]; };",
           "static const BankProgram factoryBank[] = {"]
    for name, v in PROGRAMS:
        v = dict(v)
        if name in levels:
            v["volume"] = levels[name]
        for k, x in v.items():
            _, _, _, lo, hi, _, _, _, _ = panel.params[panel.ID[k]]
            assert lo <= x <= hi, (name, k, x)
        assert len(name) <= 24, name
        items = ", ".join("{k%s, %gf}" % (k, x) if isinstance(x, float) and x != int(x) else "{k%s, %d}" % (k, x)
                          for k, x in v.items())
        out.append('    {"%s", %d, {%s}},' % (name, len(v), items or "{0, 0}"))
    out += ["};", "}"]
    (root / "src/bl_bank.h").write_text("\n".join(out) + "\n")
    print("bank: %d programs%s" % (len(PROGRAMS), "" if levels else " (not levelled yet)"))


if __name__ == "__main__":
    main()
