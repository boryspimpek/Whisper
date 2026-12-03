#!/usr/bin/env python3
"""
Contact sheet: several frames of a song page on one image, for a quick look at a scene.

    python engine/sheet.py "songs/no plan/kinetic.html" 12.5 13 14.2     # chosen moments (s)
    python engine/sheet.py "songs/no plan/kinetic.html" --lines 3-5        # start / middle / end of lines 3..5
    python engine/sheet.py "songs/no plan/kinetic.html" --lines 4 --out c:/tmp/l4.png

Frames are rendered with headless Chrome (?render=1&t=...), like regress.py, and tiled into
rows of up to --cols frames (default 6) with the time under each one. Default output: sheet.png
next to the page (not tracked by git).
What to look for: clipped descenders (g, p, y), masks that do not fully hide the text, wrong
font (page shot before the font loaded), blur fringes, text outside the safe band, overlaps.
"""
import argparse, json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
W, H = 360, 640          # one frame on the sheet (1080x1920 / 3)
LABEL = 34


def timings(page):
    js = (page.parent / "timings.js").read_text(encoding="utf-8")
    return json.loads(js[js.index("=") + 1:].strip().rstrip(";"))


def line_times(tm, spec):
    a, _, b = spec.partition("-")
    out = []
    for l in range(int(a), int(b or a) + 1):
        ws = tm["lines"][l]["words"]
        t0 = ws[0]["start"]
        t1 = ws[-1].get("end") or ws[-1]["start"] + 0.3
        if l + 1 < len(tm["lines"]):   # 'end' = this scene complete, before the scene transition (~0.16 s)
            t1 = min(t1 + 0.1, tm["lines"][l + 1]["words"][0]["start"] - 0.22) - 0.1
        out += [(t0 + 0.05, f"L{l} start"), ((t0 + t1) / 2, f"L{l} mid"), (t1 + 0.1, f"L{l} end")]
    return out


SAFE = False


def shot(page, t, out):
    url = page.resolve().as_uri() + f"?render=1&t={t:.2f}" + ("&safe=1" if SAFE else "")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1920",
                    "--virtual-time-budget=8000", f"--user-data-dir={out}.prof", f"--screenshot={out}", url],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return Image.open(out).convert("RGB").resize((W, H), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page")
    ap.add_argument("times", nargs="*", type=float, help="moments in seconds")
    ap.add_argument("--lines", help="line or range of lines, e.g. 4 or 3-5 (start/middle/end of each)")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--out")
    ap.add_argument("--safe", action="store_true", help="draw the safe area (dashed) and the platform UI bands (red)")
    args = ap.parse_args()
    global SAFE
    SAFE = args.safe
    page = Path(args.page)
    if not page.exists():
        sys.exit(f"Brak strony: {page}")
    shots = [(t, f"{t:.2f} s") for t in args.times]
    if args.lines:
        shots += line_times(timings(page), args.lines)
    if not shots:
        sys.exit("Podaj czasy albo --lines.")
    with tempfile.TemporaryDirectory() as tmp:
        with ThreadPoolExecutor(4) as ex:
            frames = list(ex.map(lambda i: shot(page, shots[i][0], Path(tmp) / f"f{i}.png"), range(len(shots))))
    cols = min(args.cols, len(frames))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (W + 8) + 8, rows * (H + LABEL + 8) + 8), "#202020")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    for i, (im, (t, name)) in enumerate(zip(frames, shots)):
        x, y = 8 + (i % cols) * (W + 8), 8 + (i // cols) * (H + LABEL + 8)
        sheet.paste(im, (x, y))
        label = name if name.endswith(" s") else f"{name}  {t:.2f} s"
        draw.text((x + 6, y + H + 6), label, fill="#e0e0e0", font=font)
    out = Path(args.out) if args.out else page.parent / "sheet.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
