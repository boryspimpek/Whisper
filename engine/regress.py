#!/usr/bin/env python3
"""
Regression check for the kinetic engine: did an engine change alter any finished song?

    python engine/regress.py            # compare every engine-based song with its baseline frames
    python engine/regress.py --update   # (re)create the baselines - only when the change is intended
    python engine/regress.py --update --only carbon_debs   # ...for one song folder only

A song page counts as engine-based when it loads engine/kinetic.js. For each such page 20 frames,
spread across the song, are rendered with headless Chrome (?render=1&t=...) at 540x960 and
compared pixel by pixel with engine/baseline/<song>/<page>/. Exit code 1 if anything differs.
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "engine" / "baseline"
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
FRAMES = 20


def engine_pages():
    for p in sorted((ROOT / "songs").glob("*/*.html")):
        if "engine/kinetic.js" in p.read_text(encoding="utf-8", errors="ignore"):
            yield p


def song_duration(page):
    js = (page.parent / "timings.js").read_text(encoding="utf-8")
    return json.loads(js[js.index("=") + 1:].strip().rstrip(";"))["duration"]


def shot(page, t, out):
    url = page.resolve().as_uri() + f"?render=1&t={t:.2f}"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1920",
                    "--virtual-time-budget=8000", f"--screenshot={out}", url],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    Image.open(out).convert("RGB").resize((540, 960), Image.LANCZOS).save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="save current frames as the new baseline")
    ap.add_argument("--only", help="check/update only song folders whose name contains this text")
    args = ap.parse_args()
    pages = [p for p in engine_pages() if not args.only or args.only in p.parent.name]
    if not pages:
        sys.exit("No engine-based song pages found.")
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for page in pages:
            name = f"{page.parent.name}/{page.stem}"
            dest = BASE / page.parent.name / page.stem
            dur = song_duration(page)
            times = np.linspace(0.3, dur - 0.2, FRAMES)
            print(f"{name}: {FRAMES} klatek ...", flush=True)
            for old in dest.glob("DIFF_*.png"):   # leftovers from a previous failed check
                old.unlink()
            for t in times:
                fname = f"t{t:06.2f}.png"
                cur = Path(tmp) / fname
                shot(page, t, cur)
                ref = dest / fname
                if args.update:
                    dest.mkdir(parents=True, exist_ok=True)
                    Image.open(cur).save(ref)
                    continue
                if not ref.exists():
                    print(f"   brak wzorca {fname} - uruchom z --update"); bad += 1; continue
                a = np.asarray(Image.open(ref), dtype=np.int16)
                b = np.asarray(Image.open(cur), dtype=np.int16)
                diff = int((np.abs(a - b).max(axis=2) > 8).sum())
                if diff:
                    bad += 1
                    keep = dest / ("DIFF_" + fname)
                    Image.open(cur).save(keep)
                    print(f"   t={t:6.2f}s  {diff} roznych pikseli  (nowa klatka: {keep})")
    if args.update:
        print(f"Zapisano wzorce w {BASE}")
    elif bad:
        print(f"\nZMIANY: {bad} klatek rozni sie od wzorca. Jesli zmiana byla zamierzona: --update.")
        sys.exit(1)
    else:
        print("\nOK: wszystkie piosenki wygladaja identycznie jak wzorzec.")


if __name__ == "__main__":
    main()
