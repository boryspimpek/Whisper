#!/usr/bin/env python3
"""
Safe-area check: which words reach into the parts of a 9:16 frame covered by the TikTok / Reels / Shorts UI.

    python engine/safecheck.py "songs/no plan/kinetic.html"
    python engine/safecheck.py songs/*/kinetic*.html          # several pages

The page is opened in headless Chrome with ?render=1&safecheck=1; the engine checks every text item shortly
after its entrance and in the middle of its time on screen (camera moves included) against K.safe
(default x 90-960, y 260-1600: top ~120 px, bottom ~320 px and the right rail ~120 px are covered by UI).
Decorations are not checked. Only reports; nothing is changed. Exit code 1 when something sticks out.
See the zones on screenshots: python engine/sheet.py <page> --safe ...
"""
import html, json, os, re, shutil, subprocess, sys
from pathlib import Path

# Chrome: CHROME_PATH env var, else the usual install locations (Windows, macOS, Linux)
CHROME = os.environ.get("CHROME_PATH") or next((p for p in [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    str(Path.home() / "AppData/Local/Google/Chrome/Application/chrome.exe"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
] if Path(p).exists()), None) or shutil.which("google-chrome") or shutil.which("chromium") or "chrome"


def where(page, t0):
    """'L3 w5' for the lyric word starting at t0 (or '' for other text)."""
    try:
        js = (page.parent / "timings.js").read_text(encoding="utf-8")
        tm = json.loads(js[js.index("=") + 1:].strip().rstrip(";"))
    except (OSError, ValueError):
        return ""
    for l, line in enumerate(tm["lines"]):
        for w, wd in enumerate(line["words"]):
            if abs(wd["start"] - t0) < 1e-6:
                return f"L{l} w{w}"
    return ""


def check(page):
    url = page.resolve().as_uri() + "?render=1&safecheck=1"
    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1080,1920",
                          "--virtual-time-budget=20000", "--dump-dom", url],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    m = re.search(r'<pre id="safecheck">(.*?)</pre>', dom, re.S)
    if not m:
        return None
    return json.loads(html.unescape(m.group(1)))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    pages = [Path(p) for p in sys.argv[1:]]
    if not pages:
        sys.exit(__doc__)
    bad = 0
    for page in pages:
        res = check(page)
        if res is None:
            print(f"{page}: brak wyniku (strona nie na silniku albo blad JS)"); bad += 1; continue
        print(f"{page}: {'OK' if not res else str(len(res)) + ' poza bezpiecznym polem'}")
        for r in sorted(res, key=lambda r: r['t']):
            print(f"   {r['t']:7.2f} s  {where(page, r['t0']):8} {r['text'][:28]:28}  wystaje: {r['over']}")
        bad += bool(res)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
