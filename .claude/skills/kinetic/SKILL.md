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
- Wypisz przerwy bez śpiewu dłuższe niż 4 s (wstęp przed pierwszym słowem, instrumentale) i w scenariuszu zaplanuj,
  co się w nich dzieje (patrz zasady 8–9).

## 1. Zbuduj stronę na silniku `engine/`

Przeczytaj `engine/README.md` (API: `kinetic()`, `scene()`, `wd()`, `word()`, `letters()`, `fxEl()`/`fx`,
wejścia, wyjścia, `kineticStart()`). Kompletny przykład piosenki: `songs/carbon_debs/kinetic_v2.html`.

Utwórz `songs/<piosenka>/kinetic.html`, który zawiera **tylko**:
- fonty (Google Fonts, `display=block`) + `<link rel="stylesheet" href="../../engine/kinetic.css">`,
- `<style>` ze stylem piosenki: klasy fontów, tła `.bg.<nazwa>`, efekty tekstu,
- `<script src="timings.js">` i `<script src="../../engine/kinetic.js">` w `<head>`,
- w `<body>` jeden `<script>`: `kinetic({...})` → sceny → `kineticStart({hits, flashes})`.

**Nie kopiuj kodu silnika do strony piosenki.** Zanim napiszesz własną funkcję pomocniczą, sprawdź w README, czy
silnik jej już nie ma (np. `decor`, `wordSeq`, `fogLayer`, `sceneFx`, `enter:'flicker'`, `exit:{type:'blur'}`, `shine`,
`letters({wonky})`, `beatDance`, `mouthOpen`, `lineBlock`, `beatGrid`, `beatWalk`, `poseTo`, `poseMirror`,
`kinetic({fadeIn, fadeOut})`, opcja `karaoke`, przejścia scen `'fade'`/`'zoom'`/`'page'`, tryb jednego świata:
`camShots` + `worldLayer`, wejścia `'rise'`/`'blurIn'`/`'draw'`). Gdy piosenka potrzebuje czegoś nowego:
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

1. **Spójność ponad efekciarstwo:** jeden język wizualny na cały klip.
   Three.js tylko na wyraźną prośbę.
2. **Synchronizacja:** ważne wejścia na `T()`, długie efekty na `D()` (litery rozłożone na czas trwania słowa).
   Wstrząs na beatach skalowany przez `beat_strength`.
3. **Bezpieczeństwo:** pełnoekranowe błyski i zmiany jasności najwyżej ok. 3 na sekundę (epilepsja fotogenna).
4. **Kadr 9:16, bezpieczne pole:** ważny tekst w x 90–960, y 260–1600. Interfejs TikToka, Reels i Shorts zasłania
   ok. 120 px u góry, 320 px na dole (w reklamach TikToka 370 px) i 120 px z prawej (przyciski). Słowo wyśrodkowane
   na 540 z `maxw:920` wchodzi pod przyciski: duże słowa dawaj na `x≈525` z `maxw` ≤ 860 (`kinetic({rowCx:525})`).
   Dekoracje i tło mogą wychodzić poza pole, tekst nie. Sprawdza to `engine/safecheck.py`.
5. **Najpierw statyczna klatka, potem ruch.** Ruch nie uratuje złej typografii. Najpierw ułóż scenę tak, żeby
   ostatnia klatka (wszystko na miejscu) dobrze wyglądała jako zdjęcie: hierarchia wielkości, odstępy, wyrównanie,
   duże napisy ciaśniej (`letter-spacing:-.02em`). Dopiero potem dobieraj wejścia i wyjścia.
6. **Charakter wejścia pasuje do energii fragmentu.** Wolne i spokojne: `rise`, `blurIn`, `wipe`, `draw`. Uderzenia:
   `slam`, `stamp`, `drop`. Neon: `flicker`, `draw`. Najbardziej żywe jest rozbicie na litery (`letters`),
   ale tylko do krótkich słów; długie zdanie lepiej słowami albo wierszami.
7. **Odstępy w napisach niezwiązanych ze śpiewem** (tytuły, podpisy, plansze): wiersze 60–100 ms, słowa 40–70 ms,
   litery 20–40 ms, całe odsłonięcie ≤ ok. 0,8 s. Tekst piosenki idzie za wokalem (`T()`, `spread(D())`), nie za tą regułą.

**Zasady z wideo na telefon** (teledyski oglądane w feedzie: o tym, czy widz zostanie, decydują pierwsze ~3 s;
przy nowych piosenkach, gotowych nie przerabiamy). To zawsze pełne teledyski: nie robimy krótkich wersji
ani zapętlania (koniec nie musi wyglądać jak początek).

8. **Mocna pierwsza klatka.** Klatka 0 to często miniatura w feedzie, a w Reels filmik startuje bez dźwięku. Od pierwszej
   klatki ma być tekst (tytuł albo kluczowe zdanie refrenu) i najmocniejszy obraz, bez długiego wejścia z czerni.
   Długi wstęp instrumentalny wypełnij: tytuł, zapowiedź refrenu, budowanie świata.
9. **Zmiana w obrazie co 2–4 s, w nierównych odstępach.** Wyraźna zmiana to nowe słowo, cięcie, zbliżenie, nowy element.
   Jedna linijka = jedna scena spełnia to sama, ale w przerwach instrumentalnych trzeba to zaplanować. Sam ruch tła
   albo przesuwający się świat to nie zmiana. Sprawdza to `engine/deadcheck.py` na wyrenderowanym MP4.
10. **Czytelność na telefonie.** Najmniejszy tekst ok. 48 px. Na jasnym albo ruchliwym tle obrys lub cień;
    kontrast przed ozdobnością.

## 3. Sprawdzanie (zawsze przed oddaniem)

```bash
# składnia: silnik + skrypt strony razem
python -c "import re;s=open('kinetic.html',encoding='utf-8').read();open('k.js','w',encoding='utf-8').write(open('../../engine/kinetic.js',encoding='utf-8').read()+re.findall(r'<body>\s*<script>(.*?)</script>',s,re.S)[0])" && node --check k.js
# arkusz klatek (z głównego folderu): początek / środek / koniec każdej linijki, albo wybrane chwile
python engine/sheet.py "songs/<piosenka>/kinetic.html" --lines 0-4 --out "<scratchpad>/sheet_0-4.png"
python engine/sheet.py "songs/<piosenka>/kinetic.html" 12.5 12.6 12.8 --out "<scratchpad>/fx.png"
```
- Pliki pomocnicze (`k.js`, arkusze) zapisuj w scratchpadzie (`--out`), nie w folderze piosenki.
- Arkusz po każdej zbudowanej partii scen (`--lines`), a dla każdego specjalnego efektu kilka chwil w trakcie
  (wejście, środek, koniec ruchu). Obejrzyj je.
- Szukaj: tekstu uciętego przy krawędzi, ogonków liter uciętych przez maskę (g, p, y przy `rise`, `wipe`, `erase`),
  masek, które nie chowają w całości tekstu, nachodzących na siebie słów, nieczytelnego tekstu na tle,
  zamglonych obwódek po rozmyciu, pustych kadrów, złego fontu (kadr zrobiony przed załadowaniem fontu:
  dopisz go do `kinetic({fonts})`).
- Bezpieczne pole: `python engine/safecheck.py "songs/<piosenka>/kinetic.html"` musi być „OK” albo każdy wyjątek
  ma powód (np. dekoracyjny cudzysłów). Strefy na zrzutach: `sheet.py ... --safe`.
- Po pierwszym renderze MP4: `python engine/deadcheck.py "<mp4>"`; zgłoszone odcinki obejrzyj i powiedz o nich autorowi.
- WebGL (jeśli jest) wymaga `--use-angle=swiftshader --enable-unsafe-swiftshader`. Chrome bez okna nie dekoduje
  audio i nie czyta `fetch` z `file://`; to nie są błędy strony.
- Powiedz autorowi wprost, że widzisz tylko klatki: tempo i wyczucie ruchu ocenia on na żywo.

- Jeśli zmieniałeś `engine/`: `python engine/regress.py` musi dać „OK”.

## 4. Oddanie

Link do pliku, lista scen (1 linijka na scenę: co robi tekst i tło), co sprawdzone, a co trzeba ocenić na żywo,
oraz 1–2 konkretne pytania o kierunek. Poprzednie wersje zostaw do porównania (nowy plik, np. `kinetic_v2.html`),
jeśli autor o to prosi. Gdy autor zaakceptuje gotową piosenkę: `python engine/regress.py --update`, żeby jej klatki
weszły do wzorców (chroni ją przed przyszłymi zmianami silnika).
