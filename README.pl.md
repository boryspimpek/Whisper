# Kinetic Lyrics

**Teledyski z animowanym tekstem (kinetic typography, 9:16) z pliku mp3 i tekstu piosenki.**

[English](README.md) · ![status: w rozwoju](https://img.shields.io/badge/status-w%20rozwoju-orange) · ![licencja: MIT](https://img.shields.io/badge/licencja-MIT-blue)

![Cztery przykładowe teledyski zrobione w tym projekcie](docs/preview.gif)

Dajesz piosenkę i jej tekst. Program znajduje moment, w którym śpiewane jest każde słowo (z dokładnością
ok. 20 ms), pozwala poprawić czasy na słuch w edytorze w przeglądarce, a potem budujesz animowaną stronę, na
której słowa pojawiają się dokładnie w rytm. Strona renderuje się do MP4 1080×1920, gotowego na TikToka, Reels,
Shorts albo jako pełny teledysk.

> 🚧 **Projekt jest ciągle rozwijany.** Rzeczy się zmieniają, a silnik rośnie z każdą nową piosenką.
> Zgłoszenia i pomysły są mile widziane.

## Jak to działa

```
piosenka.mp3 + text.txt
      │
      ▼  sync_lyrics.py      wydzielenie wokalu (Demucs) → rozpoznawanie mowy (Parakeet)
      │                      → wymuszone dopasowanie (wav2vec2 MMS_FA) → start i koniec każdego słowa
      ▼
timings.json / timings.js    ← poprawki na słuch w editor.html
      │
      ▼  kinetic.html        sceny pisane na wspólnym silniku (engine/kinetic.js)
      │
      ▼  render.js           Chrome bez okna rysuje każdą klatkę → ffmpeg
      ▼
piosenka.mp4  (1080×1920, 30/60 fps, H.264 + AAC)
```

- **Czasy słów, nie linijek.** Każde słowo ma własny start i koniec, do tego beaty i ich siłę, więc animacja
  może trafiać w spółgłoski i bębny, a nie tylko w linijki.
- **Nic nie jest wpisane na sztywno.** Animacje czytają czasy z `timings.js` (`T(linijka, słowo)`), więc po
  poprawce w edytorze teledysk od razu się dostosowuje.
- **Render co do klatki.** Każda klatka zależy tylko od czasu (`renderAt(t)`), więc MP4 wygląda dokładnie tak
  jak w przeglądarce, bez gubienia klatek, i może być rysowany w kilku kartach naraz.
- **Bez pakietów npm.** Node rozmawia z Chrome przez protokół DevTools wbudowanym WebSocketem.

## Wymagania

| | |
|---|---|
| Python 3.10+ | `pip install -r requirements.txt` (wystarczy PyTorch na CPU) |
| Node.js 22+ | do `render.js` (wbudowany WebSocket) |
| ffmpeg | w `PATH` |
| Google Chrome albo Edge | do edytora i renderu. Wykrywany sam na Windows / macOS / Linux, albo ustaw `CHROME_PATH` |

Modele pobierają się przy pierwszym uruchomieniu: Parakeet (~520 MB, do `models/`) i MMS_FA (~1,2 GB, do cache torcha).
Projekt jest rozwijany i testowany na Windowsie; inne systemy powinny działać, ale są słabiej sprawdzone.

## Szybki start

```bash
git clone https://github.com/boryspimpek/kinetic-lyrics.git
cd kinetic-lyrics
pip install -r requirements.txt
```

**1. Dodaj piosenkę.** Utwórz folder `songs/moja_piosenka/` z plikiem mp3 i `text.txt` (jedna linijka tekstu
na wiersz, wiersze zaczynające się od `#` to komentarze). Opcjonalnie dodaj `scenario.txt` ze swoim pomysłem
na teledysk.

**2. Zsynchronizuj tekst.**

```bash
cd "songs/moja_piosenka"
python ../../sync_lyrics.py "Moja Piosenka.mp3" text.txt
```

Powstaną `Moja Piosenka_timings.json`, `timings.js` i zapisany wokal `Moja Piosenka_vocals.wav`.
Słowa, których skrypt nie jest pewien, dostają flagę `check`.

**3. Popraw czasy (opcjonalnie).** Otwórz `editor.html` w Chrome lub Edge → *Otwórz folder piosenki* → słuchaj
i poprawiaj → `Ctrl+S`. Widać falę dźwięku i bloki słów; przydatne klawisze: `Spacja` odtwarzanie, `←/→`
poprzednie/następne słowo, `N` następne do sprawdzenia, `A/D` i `Z/C` przesuwają start/koniec o 10 ms,
`T` tap startu w trakcie odtwarzania, `M` miks ↔ sam wokal. Pierwszy zapis zostawia `*.backup.json`, a kolejne
uruchomienia `sync_lyrics.py` nie nadpiszą ręcznych poprawek bez `--force`.

**4. Zbuduj animację.** Utwórz `songs/moja_piosenka/kinetic.html` na silniku. API opisuje
[engine/README.md](engine/README.md), a kompletny przykład to
[songs/carbon_debs/kinetic_v2.html](songs/carbon_debs/kinetic_v2.html). Otwórz stronę w przeglądarce, żeby
zobaczyć podgląd z dźwiękiem.

**5. Wyrenderuj MP4.** Z głównego folderu repozytorium:

```bash
node render.js "songs/moja_piosenka/kinetic.html"                    # cała piosenka, 30 fps
node render.js "songs/moja_piosenka/kinetic.html" --from 10 --to 14  # szybka próbka fragmentu
node render.js "songs/moja_piosenka/kinetic.html" --fps 60 --out film.mp4
```

## Animacje z Claude Code

Sceny to kod, a projekt jest pomyślany do pisania razem z asystentem AI. W repozytorium jest skill
[Claude Code](https://claude.com/claude-code) w [.claude/skills/kinetic/](.claude/skills/kinetic/SKILL.md):
otwórz repozytorium w Claude Code i wpisz

```
/kinetic songs/moja_piosenka
```

Skill czyta tekst i czasy, a potem pyta, czego chcesz: samych napisów, historii czy czegoś innego. Jeśli nie masz
`scenario.txt`, proponuje własny scenariusz, ustala go z Tobą i dopiero wtedy bierze się do pracy.
Każdy teledysk może mieć inne podejście; dotychczasowe:

- **typografia:** słowa są głównym bohaterem, jedna linijka = jedna scena (*Carbon-Based Debts*),
- **historia:** bohater z kresek w neonowym mieście, powracające sceny śpiewu, finał jako koncert (*No Plan, No Brakes*),
- **jeden ciągły świat:** bez cięć, kamera jedzie za bohaterem przez świat, który sam się składa (*Pure Absurdity*).

Buduje stronę na silniku partiami i sprawdza ją zrzutami ekranu. Ty oglądasz efekt i prosisz o zmiany.

## Kontrole

| Polecenie | Co robi |
|---|---|
| `python engine/safecheck.py <strona>` | wypisuje słowa, które wchodzą pod interfejs TikToka / Reels / Shorts |
| `python engine/deadcheck.py <mp4>` | znajduje odcinki dłuższe niż 4 s bez wyraźnej zmiany w obrazie |
| `python engine/sheet.py <strona> 12.5 13 14` | arkusz z wybranymi klatkami, do szybkiego obejrzenia sceny |
| `python engine/regress.py` | po zmianie silnika: porównuje klatki gotowych piosenek z zapisanymi wzorcami (`--update` je tworzy) |

## Układ repozytorium

```
sync_lyrics.py      czasy słów: Demucs → Parakeet → dopasowanie CTC → końce słów → dociąganie do onsetów
editor.html         edytor czasów (działa z file://, Chrome/Edge)
render.js           strona → MP4
engine/             silnik animacji (kinetic.js, kinetic.css, API w README.md) i skrypty kontrolne
songs/<piosenka>/   mp3, text.txt, scenario.txt, czasy, kinetic*.html
.claude/skills/     skill /kinetic dla Claude Code
archive/            stare skrypty, nieużywane
```

## Przykładowe piosenki

W `songs/` są gotowe przykłady: *Carbon-Based Debts*, *Future Built*, *No Plan, No Brakes*, *Pure Absurdity*
i *Silver Rabbit*. Pokazują, co potrafi silnik, i służą jako wzory. Nagrania i teksty **nie** są objęte
licencją MIT; nie używaj ich we własnych teledyskach.

## Licencja

Kod i dokumentacja: [MIT](LICENSE). Przykładowe piosenki w `songs/`: wszelkie prawa zastrzeżone.
