# Kinetic typography do piosenek

Teledyski z animowanym tekstem (kinetic typography, pionowo 9:16, 1080×1920) do piosenek: od mp3 i tekstu
do gotowego MP4 na TikToka czy Reels.

## Jak to działa

1. **Czasy słów:** `sync_lyrics.py` wycina wokal (Demucs), rozpoznaje mowę (Parakeet) i dopasowuje każde słowo
   tekstu do nagrania (MMS_FA). Wynik: start i koniec każdego słowa oraz beaty.
2. **Poprawki:** `editor.html` (Chrome/Edge, działa z dysku) pokazuje falę dźwięku i bloki słów do ręcznej korekty.
3. **Animacja:** strona `songs/<piosenka>/kinetic.html` na wspólnym silniku `engine/` (opis API w `engine/README.md`).
   Wszystkie czasy biorą się z pliku z czasami, więc poprawki z edytora od razu działają w animacji.
4. **Render:** `render.js` rysuje klatka po klatce w Chrome bez okna i skleja MP4 w ffmpeg.

## Wymagania

Python z torch/torchaudio, demucs, sherpa-onnx, librosa; Node 22+; ffmpeg; Google Chrome.
Modele (Parakeet ok. 520 MB, MMS_FA ok. 1,2 GB) pobierają się same przy pierwszym uruchomieniu `sync_lyrics.py`.

## Użycie

```bash
cd "songs/<piosenka>"                                # w folderze: <Nazwa>.mp3 i text.txt
python ../../sync_lyrics.py "<Nazwa>.mp3" text.txt   # czasy słów → <Nazwa>_timings.json + timings.js
# poprawki: otwórz editor.html → „Otwórz folder piosenki” → Ctrl+S
# podgląd animacji: otwórz kinetic.html w przeglądarce
cd ../..
node render.js "songs/<piosenka>/kinetic.html"      # → songs/<piosenka>/<Nazwa>.mp4
python engine/regress.py                             # po zmianach w silniku: czy gotowe piosenki się nie zmieniły
```

## Piosenki

- `songs/carbon_debs/`: *Carbon-Based Debts*, styl ulotki z lat 90. i wycinków z gazet.
- `songs/future built/`, `songs/future built slow/`: *Future Built*, cały teledysk dzieje się na ekranie smartfona
  (wersja szybka i wolniejsza).
