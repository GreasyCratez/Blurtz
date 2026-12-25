"""Render settings with build/lab, print what they sound like in numbers, and draw their spectrograms on one sheet.
    python tools/lab.py jobs.txt sheet.png        a job: label | seconds | program | notes | held | id=value ...
(raw 32-bit float stereo goes to build/lab/<label>.f32)"""
import subprocess, sys, pathlib, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
root = pathlib.Path(__file__).resolve().parents[1]
out = root / "build/lab"; out.mkdir(parents=True, exist_ok=True)
SR = 44100


def render(job):
    name, secs, prog, notes, held, *kv = job
    path = "build/lab/%s.f32" % name.replace(" ", "_")
    r = subprocess.run([str(root / "build/lab.exe")], input=" ".join([path, secs, prog.replace(" ", "_"), notes, held] + kv) + "\n", capture_output=True, text=True, cwd=root)
    if r.returncode: sys.exit(r.stderr)
    return np.fromfile(root / path, "<f4").reshape(-1, 2), r.stdout.split("\t")


def logspec(x, bands=150, hop=512, n=4096):
    x = np.pad(x, (n // 2, n))
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    m = np.abs(np.fft.rfft(fr)) / (n / 4)
    f = np.geomspace(30, 16000, bands + 1); idx = np.clip((f * n / SR).astype(int), 1, n // 2)
    return np.stack([m[:, a:max(a + 1, b)].max(1) for a, b in zip(idx, idx[1:])], 1)


def describe(y):
    x = y.mean(1); s = logspec(x); db = 20 * np.log10(s + 1e-6)
    flux = np.maximum(0, np.diff(np.maximum(db, -65), axis=0)).mean(1)
    thr = flux.mean() + 1.0 * flux.std(); on = np.sum((flux[1:-1] > thr) & (flux[1:-1] >= flux[2:]) & (flux[1:-1] > flux[:-2]))
    f = np.geomspace(30, 16000, 151)[:-1]; p = (s ** 2).sum(0); cen = np.exp((p * np.log(f)).sum() / p.sum())
    env = np.sqrt((x[:len(x) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = 20 * np.log10(env + 1e-6)
    lr = 10 * np.log10(((y[:, 0] ** 2).sum() + 1e-12) / ((y[:, 1] ** 2).sum() + 1e-12))
    c = np.corrcoef(y.T)[0, 1]
    return "rms %5.1f pk %.2f  onsets/s %4.1f  centre %5.0f Hz  level spread %4.1f dB  L-R %+.1f corr %+.2f" % (
        20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9), np.abs(y).max(), on / (len(x) / SR), cen, np.percentile(e, 90) - np.percentile(e, 20), lr, c), db


if __name__ == "__main__":
    jobs = [[p.strip() for p in l.split("|")] for l in open(sys.argv[1]) if l.strip() and l[0] != "#"]
    jobs = [j[:5] + (j[5].split() if len(j) > 5 else []) for j in jobs]
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(render, jobs))
    W, H = 620, 190; cols = 3
    sheet = Image.new("RGB", (cols * W, ((len(jobs) + cols - 1) // cols) * H), (20, 20, 24)); d = ImageDraw.Draw(sheet)
    for i, (job, (y, info)) in enumerate(zip(jobs, res)):
        t, db = describe(y)
        print("%-18s %s  cpu %s steps %s %s" % (job[0], t, info[1], info[2], info[3].strip()))
        g = np.clip((db.T[::-1] + 80) / 65, 0, 1)
        im = Image.fromarray(np.stack([(g ** .7 * 255), (g ** 1.6 * 230), (np.sin(g * 3.1) * 130)], -1).astype(np.uint8)).resize((W - 8, H - 22))
        x0, y0 = i % cols * W, i // cols * H
        sheet.paste(im, (x0 + 4, y0 + 20)); d.text((x0 + 6, y0 + 4), job[0] + "  " + " ".join(job[5:])[:95], fill=(255, 230, 160))
    sheet.save(sys.argv[2])
