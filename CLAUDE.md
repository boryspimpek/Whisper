# Kinetic typography do piosenek

Projekt robi teledyski z animowanym tekstem (kinetic typography, format 9:16) do piosenek.
Rozmawiamy po polsku. Autor nie jest reżyserem ani motion designerem: od Claude'a oczekuje
pomysłów i rekomendacji, a sam ocenia efekt na żywo.

## Ścieżka pracy dla piosenki

1. `songs/<piosenka>/` zawiera `<Nazwa>.mp3` i `text.txt` (jedna linijka tekstu na wiersz, `#` = komentarz).
   Opcjonalnie `scenario.txt` ze scenariuszem od autora.
2. `python ../../sync_lyrics.py "<Nazwa>.mp3" text.txt` uruchomione w folderze piosenki tworzy:
   - `<Nazwa>_timings.json`: start i koniec każdego słowa, flagi `check`, beaty, `beat_strength`,
   - `timings.js`: ten sam JSON jako `window.TIMINGS = {...}`; czytają go animacje,
   - `<Nazwa>_vocals.wav`: wokal z Demucsa (cache).
   JSON z polem `edited` (ręczne poprawki z edytora) NIE zostanie nadpisany bez `--force`.
3. `editor.html` (otwierany w Chrome lub Edge): „Otwórz folder piosenki” → poprawki → Ctrl+S.
   Zapis tworzy JSON, `timings.js` i przy pierwszym zapisie `*.backup.json` (stan sprzed edycji).
4. Teledysk: `songs/<piosenka>/kinetic*.html` na wspólnym silniku `engine/`, robiony skillem `/kinetic`
   (bez scenariusza AI pyta o kierunek, proponuje własny `scenario.txt` i buduje po jego uzgodnieniu).
5. Render MP4: `node render.js "songs/<piosenka>/kinetic.html"` (z głównego folderu) → `<Nazwa mp3>.mp4` obok strony,
   1080x1920, 30 fps, H.264 + AAC. Chrome bez okna rysuje klatki przez `renderAt(t)` w kilku kartach naraz
   (`--tabs 4`), klatki idą prosto do ffmpeg. Opcje: `--fps 60`, `--from 10 --to 14` (próbka; dźwięk wycinka jest
   wyciszany na brzegach, `--afade in,out`), `--out plik.mp4`,
   `--png` (bez strat, ok. 3x wolniej).
6. Kontrole kadru i tempa (tylko raport): `python engine/safecheck.py <strona>` (słowa pod interfejsem platformy),
   `python engine/deadcheck.py <mp4>` (odcinki > 4 s bez wyraźnej zmiany w obrazie). Bez pakietów npm (protokół DevTools przez wbudowany WebSocket Node'a).

## Pliki

- `engine/`: wspólny silnik animacji (`kinetic.js`, `kinetic.css`, API w `README.md`).
  Zmiany tylko przez dokładanie nowych opcji; po każdej zmianie `python engine/regress.py`
  (porównuje klatki gotowych piosenek z `engine/baseline/`).

- `sync_lyrics.py`: Demucs → Parakeet (kotwice) → wymuszone dopasowanie CTC (MMS_FA) → konce slow
  z energii wokalu → dociąganie startów do onsetów. Słowa po końcu tekstu dopisuje jako linijkę `extra`.
- `render.js`: render strony do MP4 (patrz punkt 5 wyżej).
- `editor.html`: edytor czasów (fala, bloki słów, tyk na startach, tap T, flagi). Działa z `file://`.
- `songs/carbon_debs/`: pierwsza skończona piosenka i wzorzec:
  - `kinetic_v2.html`: animacja na silniku `engine/` (przykład piosenki): spokojna kamera 2D, wyjścia słów, typewriter, wipe.
  - Był też eksperyment 3D (Three.js), już usunięty: autor zdecydował, że spójny styl 2D jest ważniejszy niż 3D.
- `archive/`: stare skrypty (`timings.py`, `align_lyrics.py`), nieużywane.
- `models/`: modele sherpa-onnx (Parakeet); MMS_FA leży w `~/.cache/torch`.

## Środowisko

Windows, Python z torch/torchaudio (CPU), demucs, sherpa-onnx, librosa; Node 24; ffmpeg 9.1;
Chrome w `C:/Program Files/Google/Chrome/Application/chrome.exe` (zrzuty ekranu w trybie bez okna);
skrypty szukają go same w typowych miejscach (Windows/macOS/Linux) albo biorą ze zmiennej `CHROME_PATH`.
Nazwy plików mają spacje: zawsze w cudzysłowie; w HTML `src="Nazwa%20Piosenki.mp3"`.
