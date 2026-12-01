#!/usr/bin/env python3
"""
Czasy slow w piosence: oddzielenie wokalu + rozpoznawanie mowy + dopasowanie do znanego tekstu.

    python timings.py piosenka.mp3 tekst.txt                -> piosenka_timings.json
    python timings.py piosenka.mp3 tekst.txt --out t.json

Jak to dziala:
  1. Spleeter (ONNX) wyciaga wokal z nagrania.
  2. Parakeet TDT 0.6B (NVIDIA, ONNX, angielski) rozpoznaje slowa z czasami - osobno na wokalu i na
     calym miksie.
  3. Rozpoznane slowa sa dopasowywane do Twojego tekstu (wyrownanie sekwencji, toleruje bledy
     rozpoznawania i liczby typu "38" = "thirty eight").
  4. "source" przy kazdym slowie: "asr" = rozpoznane, "fuzzy" = dopasowane do podobnie brzmiacego
     slowa, "interpolated" = czas wyliczony miedzy sasiadami. Te dwa ostatnie warto sprawdzic.
  5. Wykrywa tez tempo i beaty (librosa) - przydaja sie do animacji.

Instalacja:  pip install sherpa-onnx librosa soundfile numpy   (+ ffmpeg w PATH dla plikow MP3)

Modele (~520 MB) pobieraja sie automatycznie z GitHuba (k2-fsa/sherpa-onnx) do folderu models/.
"""
import argparse, bz2, json, re, sys, tarfile, urllib.request
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
GH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
SPLEETER = ("source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2", "sherpa-onnx-spleeter-2stems-fp16")
PARAKEET = ("asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")


# ------------------------------------------------------------------ models
def ensure_model(spec):
    url_part, dirname = spec
    target = MODELS / dirname
    if target.exists():
        return target
    MODELS.mkdir(exist_ok=True)
    arc = MODELS / Path(url_part).name
    if not arc.exists():
        print(f"Pobieram model {dirname} (jednorazowo)...")
        tmp = arc.with_suffix(".part")

        last = [-1]

        def hook(n, bs, total):
            if total > 0:
                pct = min(100, n * bs * 100 // total)
                if pct != last[0]:
                    last[0] = pct
                    print(f"\r  {pct:3d}%", end="", flush=True)
        urllib.request.urlretrieve(GH + url_part, tmp, hook)
        print()
        tmp.rename(arc)
    print(f"Rozpakowuje {arc.name}...")
    with tarfile.open(arc, "r:bz2") as tf:
        try:
            tf.extractall(MODELS, filter="data")
        except TypeError:  # Python < 3.12
            tf.extractall(MODELS)
    arc.unlink()
    return target


# ------------------------------------------------------------------ text helpers
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen " \
       "sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n):
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    if n < 1000:
        return [ONES[n // 100], "hundred"] + (num_words(n % 100) if n % 100 else [])
    if n < 10000:
        return num_words(n // 1000) + ["thousand"] + (num_words(n % 1000) if n % 1000 else [])
    return [str(n)]


def norm_parts(word):
    """'Carbon-based,' -> ['carbon','based'];  '38' -> ['thirty','eight']"""
    out = []
    for part in re.split(r"[-‐-―/]+", word.lower()):
        p = re.sub(r"[^\w']", "", part).replace("'", "")
        if not p:
            continue
        if p.isdigit():
            out += num_words(int(p))
        else:
            out.append(p)
    return out


def load_lyrics(path):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    words = []  # dict(line, idx_in_line, text)
    for li, line in enumerate(lines):
        for wi, w in enumerate(line.split()):
            words.append(dict(line=li, i=wi, text=w))
    return lines, words


# ------------------------------------------------------------------ audio
def load_audio(path, sr, mono):
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=mono)
    return y.astype(np.float32)


def separate_vocals(path):
    import sherpa_onnx as so
    m = ensure_model(SPLEETER)
    cfg = so.OfflineSourceSeparationConfig(model=so.OfflineSourceSeparationModelConfig(
        spleeter=so.OfflineSourceSeparationSpleeterModelConfig(
            vocals=str(m / "vocals.fp16.onnx"), accompaniment=str(m / "accompaniment.fp16.onnx")),
        num_threads=4))
    sep = so.OfflineSourceSeparation(cfg)
    y = load_audio(path, 44100, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    out = sep.process(44100, np.ascontiguousarray(y))
    v = np.array(out.stems[0].data, dtype=np.float32)
    return v.mean(axis=0), out.sample_rate


def split_points(y, sr, lo=30.0, hi=50.0):
    """cut long audio at the quietest ~0.6 s moment so the ASR sees 30-50 s chunks"""
    hop = int(0.05 * sr)
    rms = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, mode="same"))[::hop]
    rms = np.convolve(rms, np.ones(12) / 12, mode="same")
    n = len(y) / sr
    cuts = [0.0]
    while n - cuts[-1] > hi:
        a, b = int((cuts[-1] + lo) / 0.05), int((cuts[-1] + hi) / 0.05)
        seg = rms[a:b]
        cuts.append((a + int(np.argmin(seg))) * 0.05)
        print(f"   ciecie fragmentu w {cuts[-1]:.1f}s")
    cuts.append(n)
    return cuts


_rec = None


def recognizer():
    global _rec
    if _rec is None:
        import sherpa_onnx as so
        m = ensure_model(PARAKEET)
        _rec = so.OfflineRecognizer.from_transducer(
            encoder=str(m / "encoder.int8.onnx"), decoder=str(m / "decoder.int8.onnx"),
            joiner=str(m / "joiner.int8.onnx"), tokens=str(m / "tokens.txt"),
            model_type="nemo_transducer", num_threads=4)
    return _rec


def asr_words(y16):
    """returns list of (word, start_time) from Parakeet token timestamps"""
    rec = recognizer()
    words = []
    for a, b in zip(*(lambda c: (c[:-1], c[1:]))(split_points(y16, 16000))):
        seg = y16[int(a * 16000):int(b * 16000)]
        st = rec.create_stream()
        st.accept_waveform(16000, seg)
        rec.decode_stream(st)
        r = st.result
        cur, t0 = "", None
        for tok, ts in zip(r.tokens, r.timestamps):
            if tok.startswith(" ") or tok.startswith("▁") or t0 is None:
                if cur.strip():
                    words.append((cur.strip(), t0))
                cur, t0 = tok.lstrip(" ▁"), a + ts
            else:
                cur += tok
        if cur.strip():
            words.append((cur.strip(), t0))
    return words


# ------------------------------------------------------------------ alignment
def sim(a, b):
    if a == b:
        return 2.0
    r = SequenceMatcher(None, a, b).ratio()
    return 2.0 * r - 0.6 if r >= 0.5 else -1.0


def align(lyr_units, asr_units, gap=-0.45):
    """Needleman-Wunsch; returns dict lyric_unit_index -> asr_unit_index"""
    n, m = len(lyr_units), len(asr_units)
    S = np.zeros((n + 1, m + 1), dtype=np.float32)
    P = np.zeros((n + 1, m + 1), dtype=np.int8)
    S[1:, 0] = gap * np.arange(1, n + 1); P[1:, 0] = 1
    S[0, 1:] = 0.0; P[0, 1:] = 2   # extra words before the lyrics start are free
    for i in range(1, n + 1):
        li = lyr_units[i - 1]
        for j in range(1, m + 1):
            d = S[i - 1, j - 1] + sim(li, asr_units[j - 1])
            u = S[i - 1, j] + gap          # lyric word not recognised
            l = S[i, j - 1] + gap * 0.6    # extra recognised word (ad-libs, repeats)
            if d >= u and d >= l:
                S[i, j], P[i, j] = d, 0
            elif u >= l:
                S[i, j], P[i, j] = u, 1
            else:
                S[i, j], P[i, j] = l, 2
    # extra words after the lyrics end are free too: start traceback at the best (earliest) end
    j = int(np.argmax(S[n, :]))
    i, match = n, {}
    while i > 0 or j > 0:
        p = P[i, j] if i > 0 and j > 0 else (1 if j == 0 else 2)
        if p == 0:
            match[i - 1] = (j - 1, sim(lyr_units[i - 1], asr_units[j - 1]) > 0)
            i, j = i - 1, j - 1
        elif p == 1:
            i -= 1
        else:
            j -= 1
    return match


def align_words(lyric_words, asr):
    """map each lyric word to a start time (or None) using sub-word units"""
    lu, lu_owner = [], []
    for k, w in enumerate(lyric_words):
        for p in norm_parts(w["text"]) or ["_"]:
            lu.append(p); lu_owner.append(k)
    au, au_time = [], []
    for w, t in asr:
        parts = norm_parts(w)
        for j, p in enumerate(parts):
            au.append(p); au_time.append(t + 0.18 * j)  # crude spacing for split numbers
    match = align(lu, au)
    times = [None] * len(lyric_words)
    fuzzy = [False] * len(lyric_words)
    for ui, (aj, good) in sorted(match.items()):
        k = lu_owner[ui]
        if times[k] is None:
            times[k] = au_time[aj]
            fuzzy[k] = not good
    used = set(aj for aj, _ in match.values())
    extras = [(au[j], au_time[j]) for j in range(len(au)) if j not in used]
    return times, fuzzy, extras


def interpolate(words, times):
    src = ["asr" if t is not None else "interpolated" for t in times]
    n = len(times)
    known = [i for i, t in enumerate(times) if t is not None]
    if not known:
        raise SystemExit("Nie rozpoznano zadnego slowa - sprawdz plik audio i jezyk tekstu (model jest angielski).")
    weight = [max(1, len(re.sub(r"\W", "", w["text"]))) for w in words]
    step = lambda k: max(0.18, 0.065 * weight[k])   # typical sung length of word k
    i = 0
    while i < n:
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < n and times[j] is None:
            j += 1                       # run of unknown words i..j-1
        prev, nxt = i - 1, j
        if prev < 0:
            t = times[nxt]
            for k in range(j - 1, i - 1, -1):
                t -= step(k); times[k] = max(0.0, t)
        elif nxt >= n:
            t = times[prev]
            for k in range(i, j):
                t += step(k - 1); times[k] = t
        else:
            # singers rarely pause before an unrecognised word: place the run right after the previous
            # word; fall back to spreading it evenly if it would not fit before the next known word
            t, ok, cand = times[prev], True, []
            for k in range(i, j):
                t += step(k - 1); cand.append(t)
            if cand[-1] > times[nxt] - 0.12:
                tot = sum(weight[prev:nxt])
                cand = [times[prev] + (times[nxt] - times[prev]) * sum(weight[prev:k]) / tot for k in range(i, j)]
            times[i:j] = cand
        i = j
    # keep monotonic
    for i in range(1, n):
        if times[i] < times[i - 1] + 0.05:
            times[i] = times[i - 1] + 0.05
    return times, src


def main():
    ap = argparse.ArgumentParser(description="Czasy slow w piosence (wokal + Parakeet + dopasowanie do tekstu)")
    ap.add_argument("audio"); ap.add_argument("lyrics")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    try:
        import sherpa_onnx, librosa  # noqa: F401
    except ImportError:
        sys.exit("Brakuje bibliotek. Zainstaluj: pip install sherpa-onnx librosa soundfile numpy")
    audio = Path(args.audio)
    lines, lwords = load_lyrics(args.lyrics)

    print("1/4 Oddzielam wokal...")
    voc, vsr = separate_vocals(audio)
    import librosa
    voc16 = librosa.resample(voc, orig_sr=vsr, target_sr=16000).astype(np.float32)
    mix16 = load_audio(audio, 16000, mono=True)

    print("2/4 Rozpoznaje slowa (wokal i miks)...")
    asr_v = asr_words(voc16)
    asr_m = asr_words(mix16)

    print("3/4 Dopasowuje do tekstu...")
    tv, fv, extras_v = align_words(lwords, asr_v)
    tm, fm, extras_m = align_words(lwords, asr_m)
    good_v = sum(1 for t, f in zip(tv, fv) if t is not None and not f)
    good_m = sum(1 for t, f in zip(tm, fm) if t is not None and not f)
    # the source with more confident matches leads; the other one only fills gaps that fit in between
    (tp, fp, tsec, fsec, extras) = (tv, fv, tm, fm, extras_v) if good_v >= good_m else (tm, fm, tv, fv, extras_m)
    times = [t if (t is not None and not f) else None for t, f in zip(tp, fp)]
    fz = [False] * len(times)

    def fits(i, t):
        prev = max([times[k] for k in range(i) if times[k] is not None], default=-1)
        nxt = min([times[k] for k in range(i + 1, len(times)) if times[k] is not None], default=1e9)
        return prev + 0.08 < t < nxt - 0.08
    for i in range(len(times)):            # confident matches from the second source
        if times[i] is None and tsec[i] is not None and not fsec[i] and fits(i, tsec[i]):
            times[i] = tsec[i]
    for i in range(len(times)):            # then fuzzy matches from either
        if times[i] is None:
            for t in (tp[i], tsec[i]):
                if t is not None and fits(i, t):
                    times[i], fz[i] = t, True
                    break
    times, src = interpolate(lwords, times)
    src = ["fuzzy" if f else s for f, s in zip(fz, src)]

    print("4/4 Wykrywam tempo i beaty...")
    y22 = load_audio(audio, 22050, mono=True)
    tempo, beats = librosa.beat.beat_track(y=y22, sr=22050, units="time")
    duration = len(y22) / 22050

    out_lines = [dict(line=i, text=l, words=[]) for i, l in enumerate(lines)]
    for w, t, s in zip(lwords, times, src):
        out_lines[w["line"]]["words"].append(dict(word=w["text"], start=round(float(t), 3), source=s))
    for L in out_lines:
        L["start"] = L["words"][0]["start"]
    # recognised words after the last lyric word (e.g. repeated hooks) - shown as a hint
    last = times[-1] + 0.3
    tail = [dict(word=w, start=round(float(t), 2)) for w, t in extras if t > last]

    data = dict(audio=audio.name, duration=round(duration, 3),
                tempo=round(float(np.atleast_1d(tempo)[0]), 2),
                beats=[round(float(b), 3) for b in beats], lines=out_lines,
                unmatched_after_end=tail)
    out = Path(args.out) if args.out else audio.with_name(audio.stem + "_timings.json")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print()
    for L in out_lines:
        print(f"[{L['start']:7.2f}s] {L['text']}")
        for w in L["words"]:
            flag = {"asr": "", "fuzzy": "   <- dopasowane niepewnie", "interpolated": "   <- interpolowane, sprawdz"}[w["source"]]
            print(f"      {w['start']:7.2f}s  {w['word']}{flag}")
    if tail:
        print("\nPo ostatnim slowie tekstu rozpoznano jeszcze: " + " ".join(f"{d['word']}@{d['start']}" for d in tail))
        print("Jesli to czesc piosenki (np. powtorzony refren), dopisz to do tekstu i uruchom ponownie.")
    print(f"\nTempo ~{data['tempo']} BPM. Zapisano: {out}")


if __name__ == "__main__":
    main()
