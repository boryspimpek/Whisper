#!/usr/bin/env python3
"""
Dead-air check on a rendered MP4: stretches with no clear visual change (no 'pattern interrupt').

    python engine/deadcheck.py "songs/carbon_debs/Carbon-Based Debts.mp4"
    python engine/deadcheck.py <file.mp4> --gap 4 --event 3 --plot

Short-form rule: something visibly new every ~2-4 s (new word, scene change, zoom, new element).
The video is decoded small and grey (ffmpeg, 10 fps); every frame is compared with the frame 0.5 s
earlier (mean absolute difference, 0-255). Continuous motion (a scrolling world, a drifting camera) is not a
change by itself: a moment counts as a visual change when the difference stands out above its local
background (median of +-1.5 s) by at least --event. A heuristic: check the reported places by eye.
Reports gaps between changes longer than --gap seconds, with the lyrics in that stretch.
Only reports; nothing is changed. Exit code 1 when a gap was found.
"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np

W, H, FPS, LAG = 108, 192, 10, 5      # 108x192 grey, 10 fps, compare with 0.5 s earlier


def frames(mp4):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={FPS},scale={W}:{H},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.int16)


def change_curve(f):
    d = np.zeros(len(f))
    d[LAG:] = np.abs(f[LAG:] - f[:-LAG]).mean(axis=(1, 2))
    return d


def events(d, thr):
    """times (s) of local peaks standing out above the local motion level by thr, at least 0.4 s apart"""
    base = np.array([np.median(d[max(0, i - 15):i + 16]) for i in range(len(d))])
    d = d - base
    out = []
    for i in range(1, len(d) - 1):
        if d[i] >= thr and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            t = (i - LAG / 2) / FPS          # middle of the compared window
            if not out or t - out[-1] >= 0.4:
                out.append(t)
    return out


def lyrics_between(page_dir, a, b):
    js = next(page_dir.glob("timings.js"), None)
    if not js:
        return ""
    s = js.read_text(encoding="utf-8")
    tm = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))
    ws = [w["word"] for l in tm["lines"] for w in l["words"] if a <= w["start"] < b]
    return " ".join(ws) if ws else "(bez tekstu - instrumental)"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--gap", type=float, default=4.0, help="longest allowed stretch without a change (s)")
    ap.add_argument("--event", type=float, default=2.5, help="how much a change must stand out above the local motion (grey levels, 0-255)")
    ap.add_argument("--plot", action="store_true", help="print the change curve (one line per 0.5 s)")
    args = ap.parse_args()
    mp4 = Path(args.mp4)
    f = frames(mp4)
    d = change_curve(f)
    dur = len(f) / FPS
    if args.plot:
        for i in range(0, len(d), LAG):
            print(f"{i / FPS:6.1f} s {d[i]:6.1f} " + "#" * int(d[i]))
    ev = events(d, args.event)
    marks = [0.0] + ev + [dur]
    gaps = [(a, b) for a, b in zip(marks, marks[1:]) if b - a > args.gap]
    print(f"{mp4.name}: {dur:.1f} s, {len(ev)} wyraznych zmian (srednio co {dur / max(1, len(ev)):.1f} s)")
    for a, b in gaps:
        print(f"   {a:6.1f} - {b:6.1f} s  ({b - a:.1f} s bez wyraznej zmiany)  {lyrics_between(mp4.parent, a, b)[:70]}")
    if not gaps:
        print(f"   OK: zmiana co najwyzej co {args.gap:g} s")
    sys.exit(1 if gaps else 0)


if __name__ == "__main__":
    main()
