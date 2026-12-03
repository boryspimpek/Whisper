---
name: kinetic
description: Make a music video page (HTML, 9:16) for a song folder in songs/ - from a pure lyric video (kinetic typography) to a story video with a hero, a drawn world and recurring scenes. Reads text.txt, timings.js and an optional scenario.txt, writes or checks the scenario with the author, builds scenes on the shared engine in engine/ (kinetic.js + kinetic.css) and checks them with headless screenshots. Use when the user asks for an animation / kinetic typography / teledysk / music video for a song, wants to change a scene of an existing one, or invokes /kinetic <folder>.
---

# /kinetic: teledysk do piosenki

Argument: folder piosenki, np. `songs/nowa_piosenka`. Rozmowa po polsku. Autor nie jest reżyserem: oczekuje
konkretnych pomysłów i jednej rekomendacji, a efekt ocenia na żywo.

## 0. Sprawdź wejście

- W folderze muszą być: mp3, `text.txt`, `*_timings.json` i `timings.js`.
  - Brak JSON-a: uruchom `python ../../sync_lyrics.py "<Nazwa>.mp3" text.txt` w folderze piosenki.
  - Brak `timings.js`: wygeneruj go z JSON-a (`window.TIMINGS = <json>;`).
- Wypisz linijki z czasami (indeks linijki, `słowo@start`). Na nich opiera się cała praca.
- Słowa z `check: true` bez `verified`: powiedz o nich i zaproponuj `editor.html`, zanim zaczniesz.
- Wypisz przerwy bez śpiewu dłuższe niż 4 s (wstęp, instrumentale, outro) i tempo (BPM, czy `beatGrid(2)` jest potrzebny).
- Jest już strona (`kinetic*.html`) i autor chce zmian: przeczytaj `scenario.txt` i tylko potrzebne fragmenty strony
  (strony historii mają 70–100 KB; szukaj nagłówków `// L5`, `/* ==== ... */`). Nie przepisuj działających scen.

## 1. Zapytaj autora, czego chce

Jest `scenario.txt`: to wizja autora i ma pierwszeństwo, przejdź do punktu 2 (ocena scenariusza).

Brak scenariusza: zanim cokolwiek zaproponujesz, zadaj jedno krótkie pytanie o kierunek, np.:
- same napisy (tekst jest głównym bohaterem),
- historia z bohaterem i światem,
- coś innego: autor opisuje własnymi słowami (np. abstrakcja, kolaż, klimat retro, tylko jedna scena przez cały utwór),
- „zaskocz mnie”: wybierasz sam i mówisz, dlaczego.

Dotychczasowe teledyski to **przykłady, nie zamknięta lista**. Każdy kolejny może mieć zupełnie inne podejście:

| przykład | podejście | strona |
|---|---|---|
| Carbon-Based Debts | typografia: jedna linijka = jedna scena, słowa są bohaterem | `songs/carbon_debs/kinetic_v2.html` |
| No Plan, No Brakes | historia w scenach: bohater z kresek, neonowe miasto, powracająca scena śpiewu, finał-koncert | `songs/no plan/kinetic_story.html` |
| Pure Absurdity | jeden ciągły świat bez cięć: kamera jedzie za bohaterem, rekwizyty przechodzą między wersami | `songs/pure absurdity/kinetic.html` |

## 2. Scenariusz, potem kod

**Autor dał scenariusz:** oceń wykonalność (tabela segment → ✅/⚠️ + uwagi). Upraszczaj tylko tam, gdzie naprawdę
trzeba. Kod dopiero po akceptacji.

**Brak scenariusza: zaproponuj własny.** To Twoja praca reżyserska, nie autora. Kolejność:
1. **Pomysł w kilku zdaniach:** o czym jest klip (jedno zdanie), styl wizualny, paleta, fonty, jak wygląda początek,
   środek i finał. Do tego jedna rekomendacja; najwyżej jedna wyraźnie inna alternatywa, jeśli naprawdę się waha.
   Pomysł wynika z piosenki: gatunku, tempa, treści, nastroju. Nie kopiuj stylu poprzedniego teledysku z rozpędu.
2. **Autor reaguje** („tak”, „bardziej X”, „zmień finał”). Poprawiaj, aż ustalicie wersję.
3. **Napisz `scenario.txt`** z ustaloną wersją (także przy samych napisach, wtedy krótszy) i dopiero wtedy buduj.

Format `scenario.txt` (jak w przykładowych piosenkach; nagłówki dopasuj do pomysłu, np. bez BOHATERA przy typografii):

```
# Tytuł — scenariusz teledysku (wersja 1, do akceptacji)
# POMYSŁ: jedno zdanie, o czym jest klip.
# STYL: jeden język wizualny (np. "neonowy rysunek kreską", "instrukcja montażu nocą") + paleta hex + fonty.
# BOHATER: wygląd, kolor, co robi przez cały klip.
# MOTYWY: powracające ujęcia i rekwizyty, które wracają w finale.
# ZASADY: kamera, cięcia, błyski, pas tekstu, numeracja linijek od 0.

== INTRO (0 - L0) ==
== L0  <tekst linijki> ==   [GOTOWE / wersja 2: ...]
- SŁOWO: co się dzieje dokładnie na tym słowie.
== PRZERWA INSTRUMENTALNA (ok. 40-46 s) ==
== OUTRO ==
# OTWARTE PYTANIA
```

Każda sekcja mówi, co widać, gdzie jest tekst i co dzieje się na konkretnych słowach (WIELKIMI literami).
Status `[GOTOWE]`, `[GOTOWE, wersja 2: ...]` dopisuj po zbudowaniu i po każdej przeróbce: scenariusz jest dziennikiem
projektu, a nie tylko planem.

### Wskazówki z dotychczasowych teledysków (nie reguły)

To, co sprawdziło się w historiach z bohaterem. Korzystaj, kiedy pasuje do pomysłu; inny teledysk może świadomie
robić coś odwrotnego.

- **Spójny bohater:** ten sam kształt, kolor i kreska w każdej scenie; inne postacie różnią się kolorem.
  Silnik ma postać z kresek (`stick`, `mouthOpen`), ale bohater może wyglądać zupełnie inaczej.
- **Powracające ujęcie jako kotwica:** scena wracająca w każdej części piosenki, za każdym razem trochę inna
  (w No Plan scena śpiewu: funkcja `singer(l, start, end, {gestures, light, spot, pose, zoom, back, front, update})`).
- **Przeplatanie planów:** szeroki i bliski; jedno ujęcie specjalne (np. widok z góry) na przerwę.
- **Tekst jako część świata:** szyldy, neony, ekrany, kartki; reszta słów jak w typografii (`wd`, `lineBlock`).
- **Zapowiedź i puenta:** rzecz pokazana wcześnie wraca w finale (plama na bucie, „4” odwracające się w „5”).
  Zdarzenie trwa ≥ 2 beaty, żeby widz je zapamiętał.
- **Dosłowność na słowie:** linijka ma jeden obraz, kluczowe słowa dostają akcję (SPIN = miasto się obraca).
- **Przerwy instrumentalne jako osobne numery,** nie „czekanie”.
- **Finał rośnie:** coś nowego co frazę, koniec dokładnie na ostatnim uderzeniu.
- **Ruch w rytm:** krok na beat (`beatWalk`), taniec (`beatDance`), głowa (`beatLook`), świat na mocnych beatach
  (`beatPulse`, `beatGrid(2)` przy podwójnym tempie).

## 3. Zbuduj stronę na silniku `engine/`

Przeczytaj `engine/README.md`: API (`kinetic()`, `scene()`, `wd()`, `word()`, `letters()`, `fxEl()`/`fx`, wejścia,
wyjścia, `kineticStart()`) oraz, zależnie od pomysłu, działy **„Jeden ciągły świat”** i **„Neonowy rysunek”**.

Strona `songs/<piosenka>/kinetic.html` zawiera **tylko**:
- fonty (Google Fonts, `display=block`) + `<link rel="stylesheet" href="../../engine/kinetic.css">`,
- `<style>` ze stylem piosenki: zmienne palety, klasy fontów, tła `.bg.<nazwa>`, efekty tekstu,
- `<script src="timings.js">` i `<script src="../../engine/kinetic.js">` w `<head>`,
- w `<body>` jeden `<script>`: `kinetic({...})` → sceny → `kineticStart({hits, flashes})`.

Gruntowna przeróbka gotowego klipu (np. typografia → historia): nowy plik obok (`kinetic_story.html`), stary zostaje.

**Układ skryptu dla dłuższych klipów z ilustracją** (strony muszą dać się czytać po kawałku):
1. podstawa czasu: stałe z `LS()`/`T()` (np. `INST`, `OUT`), siatka beatów, chód bohatera;
2. „zestaw świata”: funkcje rysujące rekwizyty w lokalnych współrzędnych (budynek, latarnia, neon, dom), każda
   z parametrem postępu `p` 0..1 (złożony / rozłożony, zgaszony / zapalony);
3. powracające ujęcia jako funkcje (patrz zasada 2 wyżej);
4. sceny po kolei, każda w bloku `{ const s = scene(...); ... }` z nagłówkiem `// L5 Every crack is a laser...`
   zgodnym z sekcją scenariusza;
5. tekst piosenki (gdy jest osobną warstwą) i `kineticStart`.

**Jeden ciągły świat (jak Pure Absurdity):** jedna `scene(0, DUR, ...)`, `kinetic({cam:{on:false}})`, kamera z `camShots`, warstwy
z `worldLayer` (paralaksa). Położenie wszystkiego wynika z jednego wspólnego czasu (np. `worldX(t)` / `walk(t).dist`),
dzięki temu rekwizyt wbity w L4 sam przejeżdża przez kadr w L5. Rekwizyt doczepiony do bohatera liczysz co klatkę
z `f.pts` (dłonie `lh`/`rh`, stopy `lf`/`rf`, `head`). Rzeczy, które przechodzą z planu dalekiego na bliski,
licz we współrzędnych ekranu (`worldToScreen`).

**Nie kopiuj kodu silnika do strony piosenki.** Zanim napiszesz własną funkcję pomocniczą, sprawdź w README, czy
silnik jej już nie ma (np. `decor`, `wordSeq`, `fogLayer`, `sceneFx`, `enter:'flicker'`, `exit:{type:'blur'}`, `shine`,
`letters({wonky})`, `beatDance`, `mouthOpen`, `lineBlock`, `beatGrid`, `beatWalk`, `poseTo`, `poseMirror`,
`kinetic({fadeIn, fadeOut})`, opcja `karaoke`, przejścia scen `'fade'`/`'zoom'`/`'page'`, tryb jednego świata:
`camShots` + `worldLayer`, wejścia `'rise'`/`'blurIn'`/`'draw'`). Gdy piosenka potrzebuje czegoś nowego:
- efekt tylko dla tej piosenki: `fxEl`/`sceneFx` + funkcja czasu albo `update` w stronie piosenki,
- coś, co przyda się też później (nowe wejście, wyjście, przejście sceny, ruch postaci): dopisz do `engine/kinetic.js`
  zgodnie z zasadami w `engine/README.md` (tylko dokładamy nowe nazwy), opisz to w README, a potem uruchom
  `python engine/regress.py`. Musi być „OK”, czyli gotowe piosenki się nie zmieniły.
- Funkcja strony użyta drugi raz w innej piosence (np. `singer`, latarnia, tłum) to kandydat do silnika: zaproponuj to autorowi.

**Zasady kodu:**
- Nigdy nie wpisuj czasów na sztywno. Zawsze `T(linijka,słowo)`, `E(...)`, `D(...)`, `LS(linijka)`, beaty z `BEATS`.
  Wtedy poprawki z `editor.html` od razu działają. Opis w scenariuszu („ok. 40 s”) to tylko orientacja.
- `wd(s,l,w,html,o)` = słowo powiązane z tekstem (pulsuje, gdy jest śpiewane). `word(s,t0,...)` = dekoracje.
- Wszystko jest czystą funkcją czasu `t`: żadnego stanu, żadnego `Math.random()` (używaj `rnd(seed)`).
  To warunek renderu klatka po klatce do MP4. Losowe decyzje (np. „bohater skręca losowo”) też z `rnd(numer beatu)`.
- Podział na sceny wynika ze scenariusza. Typowo: same napisy = jedna linijka, jedna scena
  (`scene(LS(i), LS(i+1), bg, exit)`); historia = linijka albo jej część, cięcia na beatach; ciągły świat = jedna scena
  i zmiany ujęć przez kamerę.
- Buduj partiami (intro + pierwsza zwrotka, refren, przerwa, ...) i po każdej partii sprawdź (punkt 5). W dużym
  klipie pokaż autorowi pierwszą partię, zanim zrobisz resztę: kierunek łatwiej poprawić wcześnie.

## 4. Zasady obrazu

Punkty 3 i 4 obowiązują zawsze (bezpieczeństwo widza i interfejs platform). Reszta to sprawdzone ustawienia
domyślne: scenariusz może świadomie zrobić inaczej, wtedy powiedz o tym autorowi.


1. **Spójność ponad efekciarstwo:** jeden język wizualny na cały klip. Three.js tylko na wyraźną prośbę.
2. **Synchronizacja:** ważne wejścia na `T()`, długie efekty na `D()` (litery rozłożone na czas trwania słowa).
   Wstrząs na beatach skalowany przez `beat_strength`.
3. **Bezpieczeństwo:** pełnoekranowe błyski i zmiany jasności najwyżej ok. 3 na sekundę (epilepsja fotogenna).
   Stroboskop reflektorów w finale: kolorowe światła, nie cały kadr na biało.
4. **Kadr 9:16, bezpieczne pole:** ważny tekst w x 90–960, y 260–1600. Interfejs TikToka, Reels i Shorts zasłania
   ok. 120 px u góry, 320 px na dole (w reklamach TikToka 370 px) i 120 px z prawej (przyciski). Słowo wyśrodkowane
   na 540 z `maxw:920` wchodzi pod przyciski: duże słowa dawaj na `x≈525` z `maxw` ≤ 860 (`kinetic({rowCx:525})`).
   Dekoracje, świat i bohater mogą wychodzić poza pole, tekst nie. Sprawdza to `engine/safecheck.py`.
5. **Najpierw statyczna klatka, potem ruch.** Ruch nie uratuje złej kompozycji. Ostatnia klatka sceny (wszystko na
   miejscu) ma dobrze wyglądać jako zdjęcie: hierarchia wielkości, odstępy, wyrównanie, duże napisy ciaśniej
   (`letter-spacing:-.02em`); z postaciami także: bohater nie zasłania tekstu, ziemia na stałej wysokości.
6. **Charakter wejścia pasuje do energii fragmentu.** Wolne i spokojne: `rise`, `blurIn`, `wipe`, `draw`. Uderzenia:
   `slam`, `stamp`, `drop`. Neon: `flicker`, `draw`. Najbardziej żywe jest rozbicie na litery (`letters`),
   ale tylko do krótkich słów; długie zdanie lepiej słowami albo wierszami.
7. **Odstępy w napisach niezwiązanych ze śpiewem** (tytuły, podpisy, plansze): wiersze 60–100 ms, słowa 40–70 ms,
   litery 20–40 ms, całe odsłonięcie ≤ ok. 0,8 s. Tekst piosenki idzie za wokalem (`T()`, `spread(D())`), nie za tą regułą.
8. **Mocna pierwsza klatka.** Klatka 0 to często miniatura, a w Reels filmik startuje bez dźwięku. Od pierwszej
   klatki ma być tytuł albo kluczowe zdanie refrenu i najmocniejszy obraz, bez długiego wejścia z czerni (w historii
   np. okładka-tytuł albo neon z tytułem nad bohaterem, ucięte na pierwszym akcencie). O tym, czy widz zostanie,
   decydują pierwsze ~3 s.
9. **Zmiana w obrazie co 2–4 s, w nierównych odstępach.** Wyraźna zmiana to nowe słowo, cięcie, zbliżenie, nowy
   element, nowe zdarzenie. Sam ruch tła albo przesuwający się świat to nie zmiana (ważne przy ciągłym świecie!).
   Sprawdza to `engine/deadcheck.py` na wyrenderowanym MP4.
10. **Czytelność na telefonie.** Najmniejszy tekst ok. 48 px. Na jasnym, ruchliwym albo rysowanym tle obrys,
    cień albo plakietka pod słowem; kontrast przed ozdobnością.

## 5. Sprawdzanie (zawsze przed oddaniem)

```bash
# składnia: silnik + skrypt strony razem
python -c "import re;s=open('kinetic.html',encoding='utf-8').read();open('k.js','w',encoding='utf-8').write(open('../../engine/kinetic.js',encoding='utf-8').read()+re.findall(r'<body>\s*<script>(.*?)</script>',s,re.S)[0])" && node --check k.js
# arkusz klatek (z głównego folderu): początek / środek / koniec każdej linijki, albo wybrane chwile
python engine/sheet.py "songs/<piosenka>/kinetic.html" --lines 0-4 --out "<scratchpad>/sheet_0-4.png"
python engine/sheet.py "songs/<piosenka>/kinetic.html" 12.5 12.6 12.8 --out "<scratchpad>/fx.png"
# próbka z dźwiękiem do obejrzenia przez autora
node render.js "songs/<piosenka>/kinetic.html" --from 32 --to 46 --out "<scratchpad>/probka.mp4"
```
- Pliki pomocnicze (`k.js`, arkusze, próbki) zapisuj w scratchpadzie (`--out`), nie w folderze piosenki.
- Arkusz po każdej zbudowanej partii scen (`--lines`), a dla każdego specjalnego efektu kilka chwil w trakcie
  (wejście, środek, koniec ruchu). Obejrzyj je.
- Szukaj: tekstu uciętego przy krawędzi, ogonków liter uciętych przez maskę (g, p, y przy `rise`, `wipe`, `erase`),
  masek, które nie chowają w całości tekstu, nachodzących na siebie słów, nieczytelnego tekstu na tle,
  zamglonych obwódek po rozmyciu, pustych kadrów, złego fontu (kadr zrobiony przed załadowaniem fontu:
  dopisz go do `kinetic({fonts})`).
- Z postaciami i światem dodatkowo: stopy na ziemi (nie w powietrzu, nie pod chodnikiem), rekwizyt w dłoni, a nie obok niej,
  bohater ten sam w każdej scenie (wysokość, kolor, kreska), skoki ciągłości na cięciach (rekwizyt znika albo
  przeskakuje), przy ciągłym świecie klatki na granicach linijek (czy świat jedzie płynnie dalej).
- Bezpieczne pole: `python engine/safecheck.py "songs/<piosenka>/kinetic.html"` musi być „OK” albo każdy wyjątek
  ma powód (np. dekoracyjny cudzysłów, szyld w świecie). Strefy na zrzutach: `sheet.py ... --safe`.
- Po pierwszym renderze MP4: `python engine/deadcheck.py "<mp4>"`; zgłoszone odcinki obejrzyj i powiedz o nich autorowi.
- WebGL (jeśli jest) wymaga `--use-angle=swiftshader --enable-unsafe-swiftshader`. Chrome bez okna nie dekoduje
  audio i nie czyta `fetch` z `file://`; to nie są błędy strony.
- Powiedz autorowi wprost, że widzisz tylko klatki: tempo i wyczucie ruchu ocenia on na żywo.
- Jeśli zmieniałeś `engine/`: `python engine/regress.py` musi dać „OK”.

## 6. Oddanie

- Link do pliku i lista scen (1 linijka na scenę: co robi tekst, bohater i tło), co sprawdzone, a co trzeba ocenić
  na żywo (z czasami, np. „przerwa 40–46 s: tempo kropki”), oraz 1–2 konkretne pytania o kierunek.
- Zaktualizuj statusy w `scenario.txt` (`[GOTOWE]`, `[GOTOWE, wersja 2: ...]`) i otwarte pytania.
- Poprzednie wersje zostaw do porównania (nowy plik), jeśli autor o to prosi.
- Gdy autor zaakceptuje gotową piosenkę: `python engine/regress.py --update --only <folder>`, żeby jej klatki weszły
  do wzorców (chroni ją przed przyszłymi zmianami silnika).
