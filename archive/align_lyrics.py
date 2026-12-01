#!/usr/bin/env python3
"""
Dopasowanie znanego tekstu piosenki do nagrania (forced alignment) z uzyciem Whispera.
Wynik: plik JSON z czasem poczatku i konca kazdego slowa, pogrupowany w linijki.

Instalacja (jednorazowo):
    pip install -U stable-ts
    # opcjonalnie, do oddzielenia wokalu od podkladu (lepsza dokladnosc):
    pip install demucs
    # potrzebny jest tez ffmpeg w PATH (Windows: winget install ffmpeg, macOS: brew install ffmpeg)

Uzycie:
    python align_lyrics.py piosenka.mp3 tekst.txt
    python align_lyrics.py piosenka.mp3 tekst.txt --vocals --model large-v3 --language en

tekst.txt: tekst piosenki, kazda linijka w osobnym wierszu (puste wiersze sa pomijane).
"""
import argparse
import json
import re
import sys
from pathlib import Path


def norm(s: str) -> str:
    """Zostaw tylko litery i cyfry (bez wielkosci liter) - do porownywania slow."""
    return re.sub(r"[^\w]", "", s.lower(), flags=re.UNICODE).replace("_", "")


def load_lyrics(path: Path):
    lines = [l.strip() for l in path.read_text(encoding="utf-8").splitlines()]
    return [l for l in lines if l]


def run_alignment(model, audio, text, language, use_vocals):
    """Wywolaj model.align(); obsluguje rozne wersje stable-ts."""
    attempts = []
    if use_vocals:
        attempts += [dict(denoiser="demucs"), dict(demucs=True)]
    attempts.append({})
    last_err = None
    for extra in attempts:
        try:
            return model.align(audio, text, language=language, **extra)
        except TypeError as e:  # nieznany argument w tej wersji stable-ts
            last_err = e
            continue
    raise last_err


def main():
    ap = argparse.ArgumentParser(description="Czasy slow w piosence (Whisper + stable-ts).")
    ap.add_argument("audio", help="plik audio, np. piosenka.mp3")
    ap.add_argument("lyrics", help="plik .txt z tekstem")
    ap.add_argument("--model", default="medium",
                    help="model Whispera: base, small, medium, large-v3 (domyslnie medium)")
    ap.add_argument("--language", default="en", help="jezyk tekstu, np. en, pl (domyslnie en)")
    ap.add_argument("--vocals", action="store_true",
                    help="najpierw oddziel wokal od muzyki (wymaga: pip install demucs)")
    ap.add_argument("--out", default=None, help="plik wynikowy JSON (domyslnie <audio>_timings.json)")
    args = ap.parse_args()

    try:
        import stable_whisper
    except ImportError:
        sys.exit("Brak biblioteki stable-ts. Zainstaluj: pip install -U stable-ts")

    audio = Path(args.audio)
    lines = load_lyrics(Path(args.lyrics))
    text = "\n".join(lines)

    print(f"Laduje model Whispera '{args.model}' (za pierwszym razem zostanie pobrany)...")
    model = stable_whisper.load_model(args.model)

    print("Dopasowuje tekst do nagrania...")
    result = run_alignment(model, str(audio), text, args.language, args.vocals)

    # --- slowa zwrocone przez model
    aligned = []
    for seg in result.segments:
        for w in seg.words:
            aligned.append(dict(text=w.word.strip(), start=float(w.start), end=float(w.end),
                                prob=float(getattr(w, "probability", 1.0) or 0.0)))

    # --- mapowanie na slowa z tekstu (po pozycjach znakow, odporne na inne dzielenie slow)
    lyric_words = []  # (linia, slowo, zakres znakow)
    pos = 0
    for li, line in enumerate(lines):
        for word in line.split():
            n = len(norm(word))
            lyric_words.append((li, word, pos, pos + n))
            pos += n

    spans = []
    p = 0
    for a in aligned:
        n = len(norm(a["text"]))
        spans.append((p, p + n, a))
        p += n

    out_lines = [dict(line=i, text=l, start=None, end=None, words=[]) for i, l in enumerate(lines)]
    for li, word, c0, c1 in lyric_words:
        hits = [a for s0, s1, a in spans if s1 > c0 and s0 < max(c1, c0 + 1)]
        if hits:
            start, end = hits[0]["start"], hits[-1]["end"]
            prob = min(h["prob"] for h in hits)
        else:
            start = end = None
            prob = 0.0
        out_lines[li]["words"].append(dict(word=word, start=start, end=end,
                                           confidence=round(prob, 3)))

    for L in out_lines:
        ts = [w for w in L["words"] if w["start"] is not None]
        if ts:
            L["start"], L["end"] = ts[0]["start"], ts[-1]["end"]

    data = dict(audio=audio.name, model=args.model, language=args.language,
                vocals_separated=args.vocals, lines=out_lines)
    out = Path(args.out) if args.out else audio.with_name(audio.stem + "_timings.json")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- podglad w konsoli
    print()
    for L in out_lines:
        print(f"[{L['start'] or 0:7.2f}s] {L['text']}")
        for w in L["words"]:
            s = "  ---  " if w["start"] is None else f"{w['start']:6.2f}s"
            flag = "   <- sprawdz" if w["confidence"] < 0.4 else ""
            print(f"      {s}  {w['word']}{flag}")
    print(f"\nZapisano: {out}")
    print("Slowa oznaczone '<- sprawdz' maja niska pewnosc - warto je odsluchac.")


if __name__ == "__main__":
    main()