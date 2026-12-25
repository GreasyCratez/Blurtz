"""Runs every part of build/probe side by side.   python tools/probe.py [--wav]"""
import os, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parents[1]
PARTS = ["bank0", "bank1", "bank2", "bank3", "stress44100", "stress48000", "stress96000", "scales", "memory", "peaks", "rates", "clocks", "keys", "display",
         "mutate", "pops"]


def one(part):
    exe = root / "build" / ("probe.exe" if os.name == "nt" else "probe")
    r = subprocess.run([str(exe), part] + [a for a in sys.argv[1:] if a == "--wav"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return part, r.returncode, r.stdout


(root / "build/demo").mkdir(parents=True, exist_ok=True)
with ThreadPoolExecutor(max(2, min(8, (os.cpu_count() or 4) // 2))) as ex:
    results = list(ex.map(one, PARTS))
results.append(one("speed"))                                    # alone, so its figure means something
bad = [p for p, code, _ in results if code]
text = "".join(o for _, _, o in results) + ("FAILED: " + ", ".join(bad) if bad else "probe: all %d parts passed" % len(results)) + "\n"
(root / "build/probe.log").write_text(text)
print(text)
sys.exit(bool(bad))
