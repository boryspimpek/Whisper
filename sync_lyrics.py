#!/usr/bin/env python3
"""
Dokladne czasy slow w piosence (poczatek + koniec kazdego slowa) dla znanego tekstu.

    python sync_lyrics.py piosenka.mp3 tekst.txt                  -> piosenka_timings.json + timings.js
    python sync_lyrics.py piosenka.mp3 tekst.txt --out t.json
    python sync_lyrics.py piosenka.mp3 tekst.txt --no-snap --no-extras

Etapy:
  1. Demucs (htdemucs) wyciaga wokal. Wynik jest zapisywany obok audio jako <nazwa>_vocals.wav
     i uzywany ponownie przy kolejnych uruchomieniach.
  2. KOTWICE: Parakeet TDT (sherpa-onnx) rozpoznaje slowa na wokalu i na miksie, a wynik jest
     dopasowywany do tekstu (Needleman-Wunsch, liczby "38" = "thirty eight"). Daje pewne, ale
     zgrubne czasy (siatka 80 ms) i rozstrzyga, ktore slowo jest ktore.
  3. LUPA: wymuszone dopasowanie CTC (wav2vec2 MMS_FA z torchaudio) dla kazdej linijki osobno,
     w oknie wyznaczonym przez kotwice. Daje start i koniec slowa z dokladnoscia ~20 ms. Znajduje
     tez slowa, ktorych Parakeet nie rozpoznal.
  4. Koniec slowa jest przedluzany, dopoki trwa glos (energia wokalu), bo CTC ucina przeciagane
     samogloski.
  5. Start slowa jest dociagany do najblizszego akcentu (onsetu) wokalu w promieniu 50 ms.
  6. Kontrola: jesli CTC i Parakeet roznia sie o > 0.3 s albo pewnosc CTC jest niska, slowo
     dostaje "check": true.
  7. Rozpoznane slowa po koncu tekstu (np. powtorzone "down down down") sa dopisywane jako
     dodatkowa linijka z "extra": true.
  8. Tempo, beaty i sila akcentu kazdego beatu (0..1) - do animacji.
  9. Obok JSON-a zapisuje timings.js (ten sam JSON jako skrypt) - z niego czytaja animacje.
     JSON z recznymi poprawkami z editor.html nie zostanie nadpisany bez --force.

Instalacja:  pip install sherpa-onnx librosa soundfile numpy torch torchaudio demucs  (+ ffmpeg w PATH)
Modele: Parakeet (~520 MB, do models/) i MMS_FA (~1.2 GB, cache torch) pobieraja sie przy pierwszym uruchomieniu.
"""
import argparse, json, re, sys, tarfile, urllib.request
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
GH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
PARAKEET = ("asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")
SR = 16000


# ================================================================== models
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
        except TypeError:
            tf.extractall(MODELS)
    arc.unlink()
    return target


# ================================================================== text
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
        out += num_words(int(p)) if p.isdigit() else [p]
    return out


def load_lyrics(path):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    words = [dict(line=li, text=w) for li, line in enumerate(lines) for w in line.split()]
    return lines, words


# ================================================================== audio
def load_audio(path, sr, mono=True):
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=mono)
    return y.astype(np.float32)


def separate_vocals(audio):
    """Demucs htdemucs -> mono vocals at 16 kHz (cached as <stem>_vocals.wav)"""
    import soundfile as sf
    cache = audio.with_name(audio.stem + "_vocals.wav")
    if cache.exists():
        print(f"   uzywam zapisanego wokalu: {cache.name}")
        return load_audio(cache, SR)
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    model = get_model("htdemucs")
    model.eval()
    y = load_audio(audio, model.samplerate, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    wav = torch.from_numpy(y)
    ref = wav.mean(0)
    mu, sd = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        src = apply_model(model, ((wav - mu) / sd)[None], device="cpu", split=True, overlap=0.25, progress=True)[0]
    vocals = (src[model.sources.index("vocals")] * sd + mu).mean(0).numpy()
    sf.write(str(cache), vocals, model.samplerate)
    print(f"   zapisano wokal: {cache.name}")
    return load_audio(cache, SR)


# ================================================================== stage 2: Parakeet anchors
def split_points(y, sr, lo=30.0, hi=50.0):
    hop = int(0.05 * sr)
    rms = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, mode="same"))[::hop]
    rms = np.convolve(rms, np.ones(12) / 12, mode="same")
    n = len(y) / sr
    cuts = [0.0]
    while n - cuts[-1] > hi:
        a, b = int((cuts[-1] + lo) / 0.05), int((cuts[-1] + hi) / 0.05)
        cuts.append((a + int(np.argmin(rms[a:b]))) * 0.05)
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
    """list of (word, start_time) from Parakeet token timestamps"""
    rec = recognizer()
    words = []
    cuts = split_points(y16, SR)
    for a, b in zip(cuts[:-1], cuts[1:]):
        st = rec.create_stream()
        st.accept_waveform(SR, y16[int(a * SR):int(b * SR)])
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


def sim(a, b):
    if a == b:
        return 2.0
    r = SequenceMatcher(None, a, b).ratio()
    return 2.0 * r - 0.6 if r >= 0.5 else -1.0


def align(lyr, asr, gap=-0.45):
    """Needleman-Wunsch; returns {lyric_unit: (asr_unit, is_good_match)}"""
    n, m = len(lyr), len(asr)
    S = np.zeros((n + 1, m + 1), dtype=np.float32)
    P = np.zeros((n + 1, m + 1), dtype=np.int8)
    S[1:, 0] = gap * np.arange(1, n + 1); P[1:, 0] = 1
    P[0, 1:] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d = S[i - 1, j - 1] + sim(lyr[i - 1], asr[j - 1])
            u = S[i - 1, j] + gap
            l = S[i, j - 1] + gap * 0.6
            if d >= u and d >= l:
                S[i, j], P[i, j] = d, 0
            elif u >= l:
                S[i, j], P[i, j] = u, 1
            else:
                S[i, j], P[i, j] = l, 2
    j = int(np.argmax(S[n, :]))
    i, match = n, {}
    while i > 0 or j > 0:
        p = P[i, j] if i > 0 and j > 0 else (1 if j == 0 else 2)
        if p == 0:
            match[i - 1] = (j - 1, sim(lyr[i - 1], asr[j - 1]) > 0)
            i, j = i - 1, j - 1
        elif p == 1:
            i -= 1
        else:
            j -= 1
    return match


def align_words(lwords, asr):
    lu, owner = [], []
    for k, w in enumerate(lwords):
        for p in norm_parts(w["text"]) or ["_"]:
            lu.append(p); owner.append(k)
    au, at, aw = [], [], []
    for w, t in asr:
        for j, p in enumerate(norm_parts(w)):
            au.append(p); at.append(t + 0.18 * j); aw.append(w)
    match = align(lu, au)
    times, fuzzy = [None] * len(lwords), [False] * len(lwords)
    for ui, (aj, good) in sorted(match.items()):
        k = owner[ui]
        if times[k] is None:
            times[k], fuzzy[k] = at[aj], not good
    used = {aj for aj, _ in match.values()}
    extras = [(au[j], at[j]) for j in range(len(au)) if j not in used]
    return times, fuzzy, extras


def interpolate(lwords, times):
    n = len(times)
    if not any(t is not None for t in times):
        raise SystemExit("Nie rozpoznano zadnego slowa - sprawdz plik audio i jezyk tekstu (model jest angielski).")
    weight = [max(1, len(re.sub(r"\W", "", w["text"]))) for w in lwords]
    step = lambda k: max(0.18, 0.065 * weight[k])
    i = 0
    while i < n:
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < n and times[j] is None:
            j += 1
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
            t, cand = times[prev], []
            for k in range(i, j):
                t += step(k - 1); cand.append(t)
            if cand[-1] > times[nxt] - 0.12:
                tot = sum(weight[prev:nxt])
                cand = [times[prev] + (times[nxt] - times[prev]) * sum(weight[prev:k]) / tot for k in range(i, j)]
            times[i:j] = cand
        i = j
    for i in range(1, n):
        times[i] = max(times[i], times[i - 1] + 0.05)
    return times


def anchors(lwords, voc16, mix16):
    """Parakeet on vocals and mix -> (start, source) per lyric word + unmatched ASR words"""
    asr_v, asr_m = asr_words(voc16), asr_words(mix16)
    tv, fv, ex_v = align_words(lwords, asr_v)
    tm, fm, ex_m = align_words(lwords, asr_m)
    good = lambda t, f: sum(1 for a, b in zip(t, f) if a is not None and not b)
    if good(tv, fv) >= good(tm, fm):
        tp, fp, ts, fs = tv, fv, tm, fm
    else:
        tp, fp, ts, fs = tm, fm, tv, fv
    # extras from both passes (separation sometimes removes echoed/doubled vocals), de-duplicated
    extras = []
    for w, t in sorted(ex_v + ex_m, key=lambda x: x[1]):
        if not any(abs(t - t2) < 0.15 for _, t2 in extras):
            extras.append((w, t))
    times = [t if (t is not None and not f) else None for t, f in zip(tp, fp)]
    src = ["asr" if t is not None else None for t in times]

    def fits(i, t):
        prev = max([times[k] for k in range(i) if times[k] is not None], default=-1)
        nxt = min([times[k] for k in range(i + 1, len(times)) if times[k] is not None], default=1e9)
        return prev + 0.08 < t < nxt - 0.08
    for i in range(len(times)):
        if times[i] is None and ts[i] is not None and not fs[i] and fits(i, ts[i]):
            times[i], src[i] = ts[i], "asr"
    for i in range(len(times)):
        if times[i] is None:
            for t in (tp[i], ts[i]):
                if t is not None and fits(i, t):
                    times[i], src[i] = t, "fuzzy"
                    break
    times = interpolate(lwords, times)
    src = [s or "interpolated" for s in src]
    return times, src, extras


# ================================================================== stage 3: CTC forced alignment
_fa = None


def fa_model():
    global _fa
    if _fa is None:
        import torchaudio
        b = torchaudio.pipelines.MMS_FA
        print("   laduje model MMS_FA (za pierwszym razem ~1.2 GB do pobrania)...")
        m = b.get_model(with_star=True)
        m.eval()
        _fa = (m, b.get_dict(star="*"))
    return _fa


def ctc_align(y16, t0, t1, parts):
    """align a list of normalized words inside [t0, t1]; returns [(start, end, score)] per word"""
    import torch
    import torchaudio.functional as F
    model, dic = fa_model()
    seg = y16[int(t0 * SR):int(t1 * SR)]
    words = ["*"] + ["".join(c for c in p if c in dic) or "*" for p in parts] + ["*"]
    tokens = [dic[c] for w in words for c in w]
    with torch.inference_mode():
        em, _ = model(torch.from_numpy(seg)[None])
    if em.shape[1] < 2 * len(tokens):
        return None
    ali, scores = F.forced_align(em, torch.tensor([tokens], dtype=torch.int32), blank=0)
    spans = F.merge_tokens(ali[0], scores[0].exp())
    ratio = len(seg) / em.shape[1] / SR
    out, k = [], 0
    for w in words:
        sp = spans[k:k + len(w)]
        k += len(w)
        out.append((t0 + sp[0].start * ratio, t0 + sp[-1].end * ratio, float(np.mean([s.score for s in sp]))))
    return out[1:-1]


# ================================================================== stages 4-5: ends + onset snapping
def rms_curve(y, hop=160):
    frames = len(y) // hop
    r = np.sqrt(np.mean(y[:frames * hop].reshape(frames, hop) ** 2, axis=1))
    return np.convolve(r, np.ones(3) / 3, mode="same"), hop / SR


def extend_end(rms, dt, start, end, limit, rel=0.25):
    """keep the word going while the vocal is still sounding (sustained vowels)"""
    a, b = int(start / dt), max(int(start / dt) + 1, int(end / dt))
    peak = rms[a:b].max() if b > a else 0
    if peak <= 0:
        return end
    i, stop = b, min(len(rms) - 1, int(limit / dt))
    while i < stop and rms[i] > rel * peak:
        i += 1
    return max(end, i * dt)


# ================================================================== main
def main():
    ap = argparse.ArgumentParser(description="Dokladne czasy slow w piosence (Demucs + Parakeet + CTC)")
    ap.add_argument("audio"); ap.add_argument("lyrics")
    ap.add_argument("--out", default=None, help="plik JSON (domyslnie <audio>_timings.json)")
    ap.add_argument("--no-snap", action="store_true", help="nie dociagaj startow do akcentow wokalu")
    ap.add_argument("--no-extras", action="store_true", help="nie dopisuj slow rozpoznanych po koncu tekstu")
    ap.add_argument("--force", action="store_true", help="nadpisz JSON nawet jesli ma reczne poprawki z edytora")
    ap.add_argument("--max-shift", type=float, default=0.30, help="maks. roznica CTC vs Parakeet zanim slowo dostanie flage (s)")
    args = ap.parse_args()
    try:
        import sherpa_onnx, librosa, torch, torchaudio, demucs  # noqa: F401
    except ImportError as e:
        sys.exit(f"Brakuje biblioteki ({e.name}). Zainstaluj: pip install sherpa-onnx librosa soundfile numpy torch torchaudio demucs")
    import librosa

    audio = Path(args.audio)
    lines, lwords = load_lyrics(args.lyrics)
    out = Path(args.out) if args.out else audio.with_name(audio.stem + "_timings.json")

    # never silently throw away hand corrections made in editor.html
    if out.exists() and not args.force:
        try:
            prev = json.loads(out.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            prev = {}
        if prev.get("edited"):
            sys.exit(f"{out.name} ma reczne poprawki z edytora (zapisane {prev['edited']}).\n"
                     f"Nie nadpisuje go. Uzyj --out inny_plik.json albo --force, jesli naprawde chcesz go zastapic.")

    print("1/6 Wyciagam wokal (Demucs)...")
    voc16 = separate_vocals(audio)
    mix16 = load_audio(audio, SR)
    duration = len(mix16) / SR

    print("2/6 Kotwice: rozpoznaje slowa (Parakeet) i dopasowuje do tekstu...")
    anc, src, extras = anchors(lwords, voc16, mix16)

    # extra words after the end of the lyrics -> one more line
    if not args.no_extras:
        tail = [(w, t) for w, t in extras if t > anc[-1] + 0.3]
        if tail:
            li = len(lines)
            lines.append(" ".join(w for w, _ in tail))
            for w, t in tail:
                lwords.append(dict(line=li, text=w, extra=True))
                anc.append(t); src.append("asr")

    print("3/6 Lupa: wymuszone dopasowanie CTC linijka po linijce...")
    n = len(lwords)
    start, end, score = list(anc), [None] * n, [None] * n
    by_line = {}
    for k, w in enumerate(lwords):
        by_line.setdefault(w["line"], []).append(k)
    for li in sorted(by_line):
        ks = by_line[li]
        nxt = by_line.get(li + 1)
        t0 = max(0.0, anc[ks[0]] - 0.6)
        t1 = min(duration, (anc[nxt[0]] - 0.02) if nxt else anc[ks[-1]] + 2.0)
        t1 = max(t1, anc[ks[-1]] + 0.4)
        parts, owner = [], []
        for k in ks:
            for p in norm_parts(lwords[k]["text"]) or ["*"]:
                parts.append(p); owner.append(k)
        # align on the vocal stem and on the full mix, keep whichever the model is more sure about
        res, best = None, -1.0
        for y in (voc16, mix16):
            r = ctc_align(y, t0, t1, parts)
            if r is not None and np.mean([x[2] for x in r]) > best:
                res, best = r, float(np.mean([x[2] for x in r]))
        if res is None:
            print(f"   linijka {li}: za krotkie okno, zostaja kotwice")
            continue
        for k in ks:
            r = [res[i] for i, o in enumerate(owner) if o == k]
            s, e, sc = r[0][0], r[-1][1], float(np.mean([x[2] for x in r]))
            start[k], end[k], score[k] = s, e, sc

    print("4/6 Kontrola zgodnosci i konce slow...")
    method, check = [], []
    for k in range(n):
        if score[k] is None:
            method.append(src[k]); check.append(True); continue
        d = abs(start[k] - anc[k])
        if src[k] == "asr" and d > args.max_shift:
            # CTC and a confident Parakeet hit disagree: trust the anchor, flag for review
            start[k], end[k] = anc[k], None
            method.append("asr"); check.append(True)
        else:
            method.append("ctc")
            # short unstressed words ("the", "of") naturally score low in rap - flag only when a low
            # score also comes with a real shift, or the score is near zero
            check.append(score[k] < 0.03 or (score[k] < 0.12 and d > 0.10) or (src[k] != "asr" and d > 0.6))
    for k in range(1, n):  # monotonic
        start[k] = max(start[k], start[k - 1] + 0.04)

    rms, dt = rms_curve(voc16)
    for k in range(n):
        limit = start[k + 1] - 0.02 if k + 1 < n else duration
        e = end[k] if end[k] is not None else start[k] + 0.15
        e = min(max(e, start[k] + 0.06), limit)
        end[k] = min(extend_end(rms, dt, start[k], e, limit), start[k] + 3.0)

    snapped = [0.0] * n
    if not args.no_snap:
        print("5/6 Dociagam starty do akcentow wokalu...")
        on = librosa.onset.onset_detect(y=voc16, sr=SR, units="time", backtrack=True, hop_length=160)
        for k in range(n):
            if len(on) == 0:
                break
            j = int(np.argmin(np.abs(on - start[k])))
            cand = float(on[j])
            lo = end[k - 1] if k else 0.0
            if abs(cand - start[k]) <= 0.05 and lo <= cand < end[k] - 0.05:
                snapped[k] = cand - start[k]
                start[k] = cand
    else:
        print("5/6 (pomijam dociaganie do akcentow)")

    print("6/6 Tempo, beaty i sila akcentow...")
    y22 = load_audio(audio, 22050)
    env = librosa.onset.onset_strength(y=y22, sr=22050)
    tempo, bfr = librosa.beat.beat_track(onset_envelope=env, sr=22050)
    beats = librosa.frames_to_time(bfr, sr=22050)
    bstr = env[bfr] / (env[bfr].max() + 1e-9) if len(bfr) else np.array([])

    out_lines = [dict(line=i, text=l, words=[]) for i, l in enumerate(lines)]
    for k, w in enumerate(lwords):
        d = dict(word=w["text"], start=round(float(start[k]), 3), end=round(float(end[k]), 3),
                 source=method[k], anchor=round(float(anc[k]), 3), anchor_source=src[k],
                 confidence=None if score[k] is None else round(score[k], 3), check=bool(check[k]))
        if w.get("extra"):
            d["extra"] = True
        out_lines[w["line"]]["words"].append(d)
    for L in out_lines:
        L["start"], L["end"] = L["words"][0]["start"], L["words"][-1]["end"]
        if any(w.get("extra") for w in L["words"]):
            L["extra"] = True

    data = dict(audio=audio.name, vocals=audio.stem + "_vocals.wav", duration=round(duration, 3),
                tempo=round(float(np.atleast_1d(tempo)[0]), 2),
                beats=[round(float(b), 3) for b in beats],
                beat_strength=[round(float(s), 2) for s in bstr],
                lines=out_lines)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    out.write_text(text, encoding="utf-8")
    # timings.js next to the JSON: the animation pages load it with <script src> (works on file://)
    js = out.with_name("timings.js")
    js.write_text(f"// generated from {out.name} by sync_lyrics.py (editor.html rewrites this on save)\n"
                  f"window.TIMINGS = {text};\n", encoding="utf-8")

    print()
    print(f"{'':6}{'slowo':16}{'start':>8}{'koniec':>8}{'kotwica':>9}{'roznica':>9}  zrodlo")
    for L in out_lines:
        print(f"[{L['start']:6.2f}s] {L['text']}" + ("   (dopisane po koncu tekstu)" if L.get("extra") else ""))
        for w in L["words"]:
            diff = (w["start"] - w["anchor"]) * 1000
            flag = "   <- sprawdz" if w["check"] else ""
            conf = f" {w['confidence']:.2f}" if w["confidence"] is not None else ""
            print(f"      {w['word'][:15]:15} {w['start']:7.2f} {w['end']:7.2f} {w['anchor']:8.2f} {diff:+7.0f}ms  "
                  f"{w['source']}/{w['anchor_source']}{conf}{flag}")
    nck = sum(1 for L in out_lines for w in L["words"] if w["check"])
    print(f"\nTempo ~{data['tempo']} BPM. Slow do sprawdzenia: {nck}. Zapisano: {out} + {js.name}")


if __name__ == "__main__":
    main()
