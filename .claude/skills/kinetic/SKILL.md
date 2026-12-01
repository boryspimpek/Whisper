---
name: kinetic
description: Make a kinetic-typography music video page (HTML, 9:16) for a song folder in songs/ - reads text.txt, timings.js and an optional scenario.txt, builds scenes on the shared engine in engine/ (kinetic.js + kinetic.css), checks them with headless screenshots. Use when the user asks for an animation / kinetic typography / teledysk for a song, or invokes /kinetic <folder>.
---

# /kinetic: animacja tekstu dla piosenki

Argument: folder piosenki, np. `songs/nowa_piosenka`. Rozmowa po polsku.

## 0. Sprawdź wejście

- W folderze muszą być: mp3, `text.txt`, `*_timings.json` i `timings.js`.
  - Brak JSON-a: uruchom `python ../../sync_lyrics.py "<Nazwa>.mp3" text.txt` w folderze piosenki.
  - Brak `timings.js`: wygeneruj go z JSON-a (`window.TIMINGS = <json>;`).
- Wypisz linijki z czasami (indeks linijki, `słowo@start`). Na nich opiera się cała praca.
- Słowa z `check: true` bez `verified`: powiedz o nich i zaproponuj `editor.html`, zanim zaczniesz.
- Jest `scenario.txt`: to wizja autora i ma pierwszeństwo. Oceń jego wykonalność (tabela segment → ✅/⚠️ + uwagi).
  Zaproponuj uproszczenia tylko tam, gdzie naprawdę trzeba; nie zaczynaj, dopóki autor nie zaakceptuje kierunku.
- Brak scenariusza: zaproponuj styl dopasowany do gatunku i treści (1 akapit + paleta + fonty) i potwierdź go z autorem.

## 1. Zbuduj stronę na silniku `engine/`

Przeczytaj `engine/README.md` (API: `kinetic()`, `scene()`, `wd()`, `word()`, `letters()`, `fxEl()`/`fx`,
wejścia, wyjścia, `kineticStart()`). Kompletny przykład piosenki: `songs/carbon_debs/kinetic_v2.html`.

Utwórz `songs/<piosenka>/kinetic.html`, który zawiera **tylko**:
- fonty (Google Fonts, `display=block`) + `<link rel="stylesheet" href="../../engine/kinetic.css">`,
- `<style>` ze stylem piosenki: klasy fontów, tła `.bg.<nazwa>`, efekty tekstu,
- `<script src="timings.js">` i `<script src="../../engine/kinetic.js">` w `<head>`,
- w `<body>` jeden `<script>`: `kinetic({...})` → sceny → `kineticStart({hits, flashes})`.

**Nie kopiuj kodu silnika do strony piosenki.** Gdy piosenka potrzebuje czegoś nowego:
- efekt tylko dla tej piosenki: `fxEl` + `fx.push(t=>...)` albo `update` w stronie piosenki,
- coś, co przyda się też później (nowe wejście, wyjście, przejście sceny): dopisz do `engine/kinetic.js`
  zgodnie z zasadami w `engine/README.md` (tylko dokładamy nowe nazwy), opisz to w README, a potem uruchom
  `python engine/regress.py`. Musi być „OK”, czyli gotowe piosenki się nie zmieniły.

**Zasady kodu:**
- Nigdy nie wpisuj czasów na sztywno. Zawsze `T(linijka,słowo)`, `E(...)`, `D(...)`, `LS(linijka)`.
  Wtedy poprawki z `editor.html` od razu działają.
- `wd(s,l,w,html,o)` = słowo powiązane z tekstem (pulsuje, gdy jest śpiewane). `word(s,t0,...)` = dekoracje.
- Wszystko jest czystą funkcją czasu `t`: żadnego stanu, żadnego `Math.random()` (używaj `rnd(seed)`).
  To warunek renderu klatka po klatce do MP4.
- Domyślnie jedna linijka tekstu = jedna scena (`scene(LS(i), LS(i+1), bg, exit)`), chyba że scenariusz mówi inaczej.

## 2. Zasady reżyserskie (wypracowane z autorem)

1. **Napisy są gwiazdą.** Tło to jedna warstwa pod spodem; tam, gdzie leży tekst, ma być spokojne lub przyciemnione.
2. **Słowo robi to, co znaczy:** fly odlatuje, down spada, slowing zwalnia, burn płonie, skreślone zostaje zgniecione.
   Szukaj takich słów w każdej linijce. To najmocniejszy chwyt.
3. **Hierarchia:** spójniki i przyimki są małe i ciche (często odpadają jako pierwsze), kluczowe słowa duże i mocne.
4. **Spójność ponad efekciarstwo:** jeden język wizualny na cały klip. Autor odrzucił wstawkę 3D, bo psuła spójność.
   Three.js tylko na wyraźną prośbę.
5. **Kamera spokojna:** reaguje tylko na słowa o rozmiarze ≥180 px, przejście ok. 1,1 s, najazd ≤ 1.07,
   odjazd do pełnego kadru przed końcem sceny. Autor ocenił szybszą kamerę jako „nerwową”.
6. **Synchronizacja:** ważne wejścia na `T()`, długie efekty na `D()` (litery rozłożone na czas trwania słowa).
   Wstrząs na beatach skalowany przez `beat_strength`.
7. **Bezpieczeństwo:** pełnoekranowe błyski i zmiany jasności najwyżej ok. 3 na sekundę (epilepsja fotogenna).
8. **Kadr 9:16:** ważny tekst w y≈300–1650, maxw ≤ 920–980 px; dół i prawy brzeg zasłania interfejs TikToka i Reels.

## 3. Sprawdzanie (zawsze przed oddaniem)

```bash
# składnia: silnik + skrypt strony razem
python -c "import re;s=open('kinetic.html',encoding='utf-8').read();open('k.js','w',encoding='utf-8').write(open('../../engine/kinetic.js',encoding='utf-8').read()+re.findall(r'<body>\s*<script>(.*?)</script>',s,re.S)[0])" && node --check k.js
# zrzuty w wybranych momentach (render=1 → pełny kadr 1080x1920, t = sekunda)
"/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu --hide-scrollbars \
  --window-size=1080,1920 --virtual-time-budget=8000 --screenshot="<scratchpad>/x_$t.png" \
  "file:///<folder projektu>/songs/<piosenka>/kinetic.html?render=1&t=$t"
```
- Pliki pomocnicze (`k.js`, zrzuty) zapisuj w scratchpadzie, nie w folderze piosenki.
- Zrób zestawienie (PIL, 6 w rzędzie, 270x480) z momentów: środek każdej sceny i każdy specjalny efekt. Obejrzyj je.
- Szukaj: tekstu uciętego przy krawędzi, nachodzących na siebie słów, nieczytelnego tekstu na tle, pustych kadrów.
- WebGL (jeśli jest) wymaga `--use-angle=swiftshader --enable-unsafe-swiftshader`. Chrome bez okna nie dekoduje
  audio i nie czyta `fetch` z `file://`; to nie są błędy strony.
- Powiedz autorowi wprost, że widzisz tylko klatki: tempo i wyczucie ruchu ocenia on na żywo.

- Jeśli zmieniałeś `engine/`: `python engine/regress.py` musi dać „OK”.

## 4. Oddanie

Link do pliku, lista scen (1 linijka na scenę: co robi tekst i tło), co sprawdzone, a co trzeba ocenić na żywo,
oraz 1–2 konkretne pytania o kierunek. Poprzednie wersje zostaw do porównania (nowy plik, np. `kinetic_v2.html`),
jeśli autor o to prosi. Gdy autor zaakceptuje gotową piosenkę: `python engine/regress.py --update`, żeby jej klatki
weszły do wzorców (chroni ją przed przyszłymi zmianami silnika).
