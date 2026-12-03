#!/usr/bin/env python3
"""
Regression check for the kinetic engine: did an engine change alter any finished song?

    python engine/regress.py            # compare every engine-based song with its baseline frames
    python engine/regress.py --update   # (re)create the baselines - only when the change is intended
    python engine/regress.py --update --only carbon_debs   # ...for one song folder only

A song page counts as engine-based when it loads engine/kinetic.js. For each such page 20 frames,
spread across the song, are rendered at 1080x1920, scaled to 540x960 and compared pixel by pixel with
engine/baseline/<song>/<page>/. Exit code 1 if anything differs.
Frames come from engine/shoot.js: one headless Chrome for the whole run, each page loaded once and its
frames drawn with renderAt(t); pages run in parallel tabs (--tabs, default 4). Repeatable bit for bit.
"""
import argparse, json, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "engine" / "baseline"
SHOOT = ROOT / "engine" / "shoot.js"
FRAMES = 20


def engine_pages():
    for p in sorted((ROOT / "songs").glob("*/*.html")):
        if "engine/kinetic.js" in p.read_text(encoding="utf-8", errors="ignore"):
            yield p


def song_duration(page):
    js = (page.parent / "timings.js").read_text(encoding="utf-8")
    return json.loads(js[js.index("=") + 1:].strip().rstrip(";"))["duration"]


def shoot(jobs, tabs, tmp):
    """render all frames with one Chrome; returns the set of pages that failed"""
    spec = Path(tmp) / "jobs.json"
    spec.write_text(json.dumps({"tabs": tabs, "jobs": jobs}), encoding="utf-8")
    r = subprocess.run(["node", str(SHOOT), str(spec)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    failed = set()
    for line in r.stdout.splitlines() + r.stderr.splitlines():
        if line.startswith("ERR"):
            print("   " + line)
            failed.add(line[4:].split(": ")[0])
    if r.returncode and not failed:
        sys.exit("shoot.js nie zadzialal: " + r.stderr)
    return failed


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="save current frames as the new baseline")
    ap.add_argument("--only", help="check/update only song folders whose name contains this text")
    ap.add_argument("--tabs", type=int, default=4, help="pages rendered in parallel")
    args = ap.parse_args()
    pages = [p for p in engine_pages() if not args.only or args.only in p.parent.name]
    if not pages:
        sys.exit("No engine-based song pages found.")
    started = time.time()
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        jobs, plan = [], []
        for n, page in enumerate(pages):
            times = np.linspace(0.3, song_duration(page) - 0.2, FRAMES)
            frames = [{"t": float(t), "out": str(Path(tmp) / f"p{n}_{i}.png")} for i, t in enumerate(times)]
            jobs.append({"page": str(page), "frames": frames})
            plan.append((page, times, frames))
        print(f"{len(pages)} stron x {FRAMES} klatek ...", flush=True)
        failed = shoot(jobs, args.tabs, tmp)
        for page, times, frames in plan:
            name = f"{page.parent.name}/{page.stem}"
            dest = BASE / page.parent.name / page.stem
            if str(page) in failed:
                print(f"{name}: BLAD renderu strony"); bad += 1; continue
            for old in dest.glob("DIFF_*.png"):   # leftovers from a previous failed check
                old.unlink()
            diffs = []
            for t, f in zip(times, frames):
                fname = f"t{t:06.2f}.png"
                cur = Image.open(f["out"]).convert("RGB").resize((540, 960), Image.LANCZOS)
                ref = dest / fname
                if args.update:
                    dest.mkdir(parents=True, exist_ok=True)
                    cur.save(ref)
                    continue
                if not ref.exists():
                    diffs.append(f"   brak wzorca {fname} - uruchom z --update"); continue
                a = np.asarray(Image.open(ref), dtype=np.int16)
                b = np.asarray(cur, dtype=np.int16)
                diff = int((np.abs(a - b).max(axis=2) > 8).sum())
                if diff:
                    keep = dest / ("DIFF_" + fname)
                    cur.save(keep)
                    diffs.append(f"   t={t:6.2f}s  {diff} roznych pikseli  (nowa klatka: {keep})")
            print(f"{name}: " + ("zapisano" if args.update else "OK" if not diffs else f"{len(diffs)} klatek inaczej"))
            for d in diffs:
                print(d)
            bad += len(diffs)
    took = f"({time.time() - started:.0f} s)"
    if args.update:
        print(f"Zapisano wzorce w {BASE} {took}")
        sys.exit(1 if bad else 0)
    if bad:
        print(f"\nZMIANY: {bad} klatek rozni sie od wzorca. Jesli zmiana byla zamierzona: --update. {took}")
        sys.exit(1)
    print(f"\nOK: wszystkie piosenki wygladaja identycznie jak wzorzec. {took}")


if __name__ == "__main__":
    main()
