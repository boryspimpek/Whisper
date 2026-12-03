# Kinetic typography engine (v1)

Silnik animacji tekstu do piosenek, format 9:16 (1080×1920). Strona piosenki zawiera tylko **styl**
(fonty, kolory, tła) i **sceny**. Mechanika jest tutaj.

Przykład kompletnej piosenki: `songs/carbon_debs/kinetic_v2.html`.

## Szkielet strony piosenki

```html
<head>
  <link href="https://fonts.googleapis.com/css2?family=...&display=block" rel="stylesheet">
  <link rel="stylesheet" href="../../engine/kinetic.css">
  <style> /* styl piosenki: klasy fontów, tła .bg.<nazwa>, efekty tekstu */ </style>
  <script src="timings.js"></script>              <!-- z sync_lyrics.py / editor.html -->
  <script src="../../engine/kinetic.js"></script>
</head>
<body>
<script>
kinetic({ audio:'Nazwa%20Piosenki.mp3', fonts:['100px "Anton"'], overlays:['grain','vignette'],
          hud:{left:'▶ SIDE A', right:'90 BPM'} });

{ const s = scene(LS(0), LS(1), 'paper', 'up');
  wd(s,0,0,'HELLO',{size:200, y:600, enter:'slam'});
  wd(s,0,1,'world',{size:120, y:800, enter:'pop', exit:{type:'fall', at:T(0,2)}}); }

kineticStart({ hits:[[T(0,0),20]], flashes:[T(0,0)] });
</script>
</body>
```

## Czasy (z `timings.js`)

| | |
|---|---|
| `T(l,w)` / `E(l,w)` / `D(l,w)` | start / koniec / długość słowa `w` w linijce `l` (od 0) |
| `LS(l)` | start linijki |
| `LN`, `TM`, `DUR`, `BEATS`, `BSTR` | linijki, cały JSON, długość utworu, beaty, siła beatów (0..1) |
| `spread(dur,n)` | opóźnienia liter rozłożone na czas trwania słowa: `delay:spread(D(l,w), 7)` |

**Nigdy nie wpisuj czasów na sztywno.** Wtedy poprawki z `editor.html` działają od razu.

## `kinetic(config)`: ustawienia (przed scenami)

| klucz | domyślnie | |
|---|---|---|
| `audio` | – | plik mp3 (spacje jako `%20`) |
| `fonts` | `[]` | fonty, na które trzeba poczekać przed pomiarem szerokości, np. `'italic 900 100px "Playfair Display"'` |
| `overlays` | `['vignette']` | dowolne z `'grain'`, `'grain2'`, `'vignette'` (błysk `#flash` jest zawsze) |
| `hud` | `null` | `{left, right}`: paski z timecode'em i kropką migającą w rytm |
| `onScene` | `null` | `(bgEl, scene) => {}`: dekoracja tła każdej sceny |
| `ransom` | 2 kolory | `{fonts:[klasy], palette:[[tło,tekst],...]}` dla `letters({ransom:true})` |
| `cam` | spokojna | `{on, zmax:1.07, fx:.4, fy:.22, move:1.1, reveal:.9, focusSize:180, revealBefore:.95}` |
| `sceneExit` | `.16` | długość przejścia sceny (s) |
| `flashAlpha` | `.55` | siła błysku |
| `fadeIn` | `null` | wejście z czerni: `.6` = przez 0,6 s od początku; `[czas, dł]` = czarno do `czas`, potem rozjaśnienie przez `dł` |
| `fadeOut` | `null` | wyjście w czerń przez ostatnie `n` s (całkiem czarno 0,15 s przed końcem). Zasłania też HUD |
| `fadeColor` | `'#000'` | kolor wejścia i wyjścia |
| `safe` | `{x0:90, x1:960, y0:260, y1:1600}` | bezpieczne pole dla `safecheck.py` i `?safe=1` |

## Budowanie scen

- `scene(start, end, bgClass, exit, {revealAt, exitDur, pageColor})`: `exit`: `'up'`, `'left'`, `'down'`, `'feed'`,
  `'fade'`, `'zoom'`, `'page'` albo `null` (twarde cięcie).
  - `'fade'`: scena płynnie przenika w następną (0,5 s),
  - `'zoom'`: scena wlatuje w kamerę (powiększa się i znika) i odsłania następną (0,45 s),
  - `'page'`: scena zagina się jak kartka od prawej krawędzi do lewej, z cieniem, a pod nią jest następna (1 s);
    kolor spodu kartki: `pageColor` (albo `kinetic({pageColor})`, domyślnie `'#e9e4d8'`).
  - `exitDur`: własna długość przejścia (s). Następna scena pojawia się odpowiednio wcześniej pod spodem.
  `'feed'` = przewijanie jak w telefonie: scena odjeżdża prosto w górę, a następna wjeżdża razem z nią od dołu
  (następna scena powinna zaczynać się dokładnie w `end` tej sceny; długość przejścia: `sceneExit`).
  Scena ma `s.bg` (tło, nie rusza się z kamerą) i `s.content` (słowa i efekty, rusza się z kamerą).
- `wd(s, l, w, html, o)`: słowo z tekstu: wchodzi na `T(l,w)` i pulsuje, dopóki jest śpiewane.
- `word(s, t0, html, o)`: dowolny element (dekoracja, kształt): `o.el = div('')` + `o.css`.
- `letters(s, t0, text, o)`: słowo z osobno animowanych liter:
  - `ransom:true`: litery wycinane z gazet (`K.ransom`), `seed` do losowania,
  - `lanim`: `'slam'`, `'pour'` (spadają z odbiciem), `'pop'`, `'type'` (maszyna do pisania), `'rise'` (wysuwają się spod krawędzi),
  - `delay: i => sekundy`, `stagger`, `lcls` (klasa liter).
- `fxEl(s, html)` + `fx.push(t => {...})` + `place(el,x,y,rot,scale)`: własne efekty liczone z czasu
  (samolot, robaki, bąbelki, auta). Używaj `rnd(seed)`, nigdy `Math.random()`.
  - `letters({wonky:[rot, dy, seed=1]})`: każda litera lekko przekrzywiona (`rot` w stopniach) i przesunięta (`dy` w em).
- `sceneFx(s, t => {...})`: jak `fx.push`, ale funkcja działa tylko wtedy, gdy scena `s` jest widoczna (szybszy render).
- `decor(s, t0, 'klasa', {html, x, y, ...})` (albo `decor(s, t0, element, {...})`): dekoracja (kształt, ikona, plakietka).
  Wskakuje (`pop`), nie jest zmniejszana do `maxw`, kamera na nią nie patrzy.
- `wordSeq(s, l, w0, w1, y, o)`: słowa `w0..w1` linijki `l` w jednym elemencie (mały podpis). Każde słowo pojawia się
  i lekko podnosi na swój start. `o` jak w `word()` (`font`, `size` domyślnie 62, `color`, ...) + `rise` (px, 18).
  Słowa to `<span class="ws">`.
- `fogLayer(s, t0, t1, {color, n, fade, y0, dy})`: miękkie plamy mgły płynące przez scenę od `t0` do `t1`
  (domyślnie fioletowe `'rgba(200,170,230,.20)'`, 6 plam, pojawianie się 1,2 s; `fade:0` = od razu).

### Opcje elementu `o`

`x` (domyślnie 540, środek), `y`, `size` (px), `font` (klasa, domyślnie `anton`), `cls`, `color`, `css`, `rot`,
`maxw` (domyślnie 920; szersze słowo zostanie zmniejszone), `z`, `t1` (zniknij w chwili t1), `grow`
(czas dla `growX`/`growY`), `focus` (czy kamera ma na nie patrzeć; domyślnie słowa ≥ `cam.focusSize`),
`update(it, lt, t)` (własna animacja co klatkę), `shine` (połysk przesuwany po tekście: liczba = prędkość, np. `shine:80`,
albo `{speed, period:140}`; gradient daje klasa piosenki z `background-size:320% 100%` i `background-clip:text`),
`flick` (czas migotania dla `enter:'flicker'`, domyślnie .42 s),
`karaoke` (słowo wypełnia się kolorem od lewej do prawej dokładnie w czasie śpiewania, od `T` do `E`:
`karaoke:'#ffd166'` albo `{color, from, to}`; podstawę daje `color`/klasa słowa, np. przygaszony biały;
nie działa z `o.el` ani `letters`).

### Wejścia `enter`

`slam` (domyślne, uderzenie z przeskalowaniem) · `pop` · `drop` (spada z góry z odbiciem) · `slideR` (wjazd z prawej) ·
`stamp` (pieczątka) · `cut` (miga i jest) · `wipe` (odsłania się od lewej) · `growX` / `growY` (rysuje się kreska) ·
`flicker` (neonówka, która się zapala: nierówne mruganie przez `flick` s) ·
`rise` (wysuwa się spod niewidocznej krawędzi, jak spod linijki: spokojne, „premium”; też `letters({lanim:'rise'})`) ·
`blurIn` (wyostrza się z rozmycia: miękkie, do wolnych fragmentów) ·
`draw` (obrys liter rysuje się kreska po kresce, potem się wypełnia; trwa tyle, ile śpiewane słowo (0,4–1,6 s),
albo `drawDur`; `drawFill:false` = zostaje sam obrys; `drawWidth` = grubość kreski; kolor z `color`/klasy słowa,
więc nie łącz z klasami o przezroczystym kolorze typu `hollow`) · `none`.

### Wyjścia `exit: {type, at, dir}`

`fall` (odpada jak naklejka) · `float` (odpływa w górę i znika) · `erase` (ścierane od lewej) ·
`crumple` (zgniecione i wyrzucone) · `scatter` (tylko `letters`: litery się rozsypują) ·
`blur` (powoli traci ostrość i zostaje; `max` px, domyślnie 6, przez `dur` s, domyślnie 1.4;
np. `exit:{type:'blur', at:E(9,5)+.15, max:7}`). `dir`: ±1, kierunek.

### Wiersze słów: `row(y, [elementy], gap=30, maxw=960, cx=K.rowCx)`

Układa elementy obok siebie na wysokości `y`. Szerokości są mierzone po wczytaniu fontów, a cały wiersz jest
wyśrodkowany na `cx` i zmniejszany, gdy jest szerszy niż `maxw`. Elementom w wierszu nie podajesz `x` ani `y`.
Przykład: `row(860, [M(s,3,2,'IN'), A(s,3,4,'MIRROR',{size:150})], 26)`. `kinetic({rowCx:530})` zmienia domyślny środek.
`addT(it,'rotate(5deg)')` w `update` dokleja transformację do elementu.

### Cała linijka w wierszach: `lineBlock(s, l, wiersze, o)`

Linijka tekstu ułożona w kilka wierszy słów (każdy wiersz to `row`). Słowa wchodzą na swoje starty, a cały blok
jest ścierany tuż przed następną linijką. Wiersze: `[[y, [[w, styl, size, enter], ...], gap], ...]`;
`styl` to klucz z `o.styles` albo obiekt opcji; `size` i `enter` są opcjonalne.
`o`: `styles`, `out` (kiedy blok znika; domyślnie `LS(l+1)-.2`, ostatnia linijka zostaje), `exitType` (`'erase'`),
`dy` (przesunięcie wszystkich wierszy), `gap` (24), `maxw` (960), `cx`, `focus`, `text: (słowo, styl) => tekst`.
Zwraca listę elementów.

```js
const ST = {B:{font:'anton'}, Y:{font:'anton', cls:'y'}, S:{font:'sm', enter:'pop'}};
lineBlock(s, 3, [[440, [[0,'S',70], [1,'B',180], [2,'B',180]]],
                 [590, [[3,'S',58], [4,'Y',130,'slam']]]], {styles:ST});
```

### Beaty jako funkcja czasu

`beatIdx(t)`: numer ostatniego beatu ≤ t (−1 przed pierwszym). `beatPulse(t, dec=7)`: 1 na beacie, potem wygasa do 0
(skalowane przez `beat_strength`). `beatProgress(t)`: numer beatu + ułamek drogi do następnego (np. 12.4).

`beatGrid(n=2, phase)`: co n-ty beat. Przydaje się, gdy `sync_lyrics` znalazł podwójne tempo (np. 152 zamiast 76 BPM).
Bez `phase` wybiera przesunięcie z mocniejszymi akcentami (tam zwykle jest stopa). Zwraca obiekt:
`G.beats`, `G.str`, `G.idx(t)`, `G.pulse(t, dec=7)`, `G.first(t)` (pierwszy beat ≥ t), `G.progress(t)`.

### Jeden ciągły świat (kamera z ujęć, paralaksa)

Do klipów bez cięć, w których kamera jedzie przez jeden świat (np. bohater idzie przez miasto). Wtedy zwykle jest
jedna `scene(0, DUR, ...)`, a kamera silnika jest wyłączona: `kinetic({cam:{on:false}})`. Tekst (`wd`, `lineBlock`)
zostaje na ekranie, a świat przesuwa się pod nim.

- Kamera to `{x, y, z}`: punkt świata w środku kadru i zoom. `{x:540, y:960, z:1}` = bez ruchu.
- `camShots([{at, cam, move, ease}, ...])` → funkcja `t => kamera`. `cam` to stała kamera albo funkcja czasu
  (np. śledzenie bohatera). Od `at` kamera przechodzi z poprzedniego ujęcia do tego przez `move` s (domyślnie 1, `eInOut`).
- `worldLayer(el, cam, {par, zpar, pulse})`: przesuwa warstwę (grupę SVG `<g>` albo element HTML) razem z kamerą.
  `par` = paralaksa (1 = świat, .12 = daleka panorama, 0 = przyklejona do ekranu); `zpar` = jak bardzo zoom działa
  na warstwę (domyślnie = `par`); `pulse: t => .012*beatPulse(t)` = lekkie pompowanie zoomu w rytm.
- `worldToScreen(kamera, x, y, par=1)` / `screenToWorld(kamera, x, y, par=1)`: przeliczanie punktów, np. żeby
  rekwizyt z ekranu wylądował w świecie albo słowo pojawiło się nad głową bohatera. `camMix(a, b, p)` miesza dwie kamery.

```js
kinetic({cam:{on:false}, fadeIn:.6, fadeOut:.75});
const s = scene(0, DUR, 'night', null);
const MB = beatGrid(2), K0 = MB.first(LS(0)), K1 = MB.beats.length-2;
const walk = t => beatWalk(t, {beats:MB, from:K0, to:K1, stride:120});
const heroX = t => 300 + walk(t).dist;
const cam = camShots([
  {at:0,      cam: t => ({x: heroX(t)+160, y:960})},              // bohater w ok. 35 % kadru
  {at:LS(10), cam: t => ({x: heroX(t)+160, y:900, z:.55}), move:1.5},   // odjazd na szeroki plan
]);
const svg = neonSvg(s, `<g id="far">...panorama...</g><g id="world">...ulica...<g id="hero"></g></g>`);
worldLayer(byId(svg,'far'), cam, {par:.2});
worldLayer(byId(svg,'world'), cam);
const f = stick(byId(svg,'hero'), {h:300});
sceneFx(s, t => { const P = walk(t).pose; P.mouth = mouthOpen(t); stickPose(f, P, heroX(t), 1450); });
```

Pełny przykład takiego klipu (pisany jeszcze bez tych funkcji): `songs/pure absurdity/kinetic.html`.

### Neonowy rysunek (ilustrowane sceny)

- `neonSvg(s, markup, {z, blur})`: warstwa SVG 1080×1920 w scenie (rusza się z kamerą). `filter="GLOW"` w markupie
  = świecenie neonu. `byId(svg,'id')` szuka elementu w tej warstwie (id mogą się powtarzać w różnych scenach).
- Postać z kresek: `const f = stick(svgLubGrupa, {h:320, color, width})`, potem w `fx` co klatkę
  `stickPose(f, poza, x, ziemiaY)`. Kąty w stopniach, 0 = w dół, + = w prawo ekranu.
  Klucze pozy: `lean`, `head`, `la1/la2`, `ra1/ra2` (ramię/przedramię), `ll1/ll2`, `rl1/rl2` (udo/łydka),
  `mouth` 0..1, `dy` (skok, ujemne = w górę), `face` (−1/0/+1: strona ust). Gotowe pozy: `POSE.stand`, `hips`, `armsUp`,
  `hail`, `dance1`, `dance2`, `step`. `mixPose(a,b,p)` = przejście między pozami, `walkPose(faza)` = krok.
  Po `stickPose` w `f.pts` są punkty (`head`, `lh`/`rh` dłonie, `lf`/`rf` stopy, `hip`, `sh`) do doczepiania rekwizytów.
- Pozy: `poseTo(P, {ra1:28, ra2:105}, p)` (dociąga wybrane stawy do celu, `p` 0..1, np. trzymanie rekwizytu),
  `poseMirror(P)` (poza w lustrze, postać zwrócona w lewo).
- Chód w rytm: `beatWalk(t, {beats, from, to, stride:116, amp, phase})` to jeden krok na beat, a stopa ląduje na uderzeniu.
  `beats` = `BEATS` albo `beatGrid(2)`, `from`/`to` = numery beatów (start i koniec marszu).
  Zwraca `{pose, steps, dist, walking}`; `dist` (px) służy do przesuwania postaci albo świata:
  `const w = beatWalk(t, {beats:MB, from:K0, to:KEND}); stickPose(f, w.pose, 300 + w.dist, 1450);`
- Śpiew i taniec: `isSung(t, l)` (czy jakieś słowo linijki `l` jest teraz śpiewane; bez `l` = dowolne słowo piosenki),
  `mouthOpen(t, l)` (gotowa wartość `mouth` do pozy; bez `l` = cała piosenka), `beatDance(t, a=POSE.dance1, b=POSE.dance2, hop=16)` (nowa poza na każdy beat, z podskokiem),
  `beatLook(t, amp=16)` (kąt `head`: głowa w lewo i w prawo na beatach).
  Przykład: `const P = beatDance(t); P.mouth = mouthOpen(t, 3); P.head = beatLook(t); stickPose(f, P, 540, 1700);`
- Przykład: `songs/no plan/kinetic_story.html`.

## `kineticStart({hits, flashes, beatAmp})`: na końcu

- `hits`: `[[czas, siła], ...]`: dodatkowe wstrząsy kamery (beaty są dodawane automatycznie),
- `flashes`: `[czas, ...]`: błyski,
- `beatAmp`: `s => 3+7*s`: siła wstrząsu dla beatu o sile `s`.

Strona obsługuje `?t=12.5` (start od 12,5 s) i `?render=1&t=12.5` (pełny kadr bez odtwarzacza, do zrzutów i renderu).
`window.renderAt(t)` i `window.ready` są dla renderu klatka po klatce.

## Arkusz klatek: `engine/sheet.py`

Kilka klatek strony na jednym obrazku (z czasem pod każdą), do oceny sceny jednym rzutem oka:

```
python engine/sheet.py "songs/no plan/kinetic.html" --lines 3-5     # początek / środek / koniec linijek 3..5
python engine/sheet.py "songs/no plan/kinetic.html" 12.5 13 14.2    # wybrane chwile
```

Domyślnie zapisuje `sheet.png` obok strony (nie trafia do gita). Opcje: `--cols 6`, `--out plik.png`,
`--safe` (rysuje bezpieczne pole: niebieska przerywana ramka, a na czerwono pasy zasłaniane przez interfejs).

## Kontrole kadru i tempa (tylko raportują, niczego nie zmieniają)

- **Bezpieczne pole:** `python engine/safecheck.py "songs/<piosenka>/kinetic.html"` wypisuje słowa, które wystają
  poza `K.safe` (domyślnie x 90–960, y 260–1600; u góry ~120 px, na dole ~320 px i ~120 px z prawej zasłania
  interfejs). Każde słowo jest sprawdzane tuż po wejściu i w środku swojego czasu na ekranie (z ruchem kamery).
  Dekoracje (`o.el`) są pomijane. Inne pole: `kinetic({safe:{x0, x1, y0, y1}})`.
  Podgląd stref na żywo: `kinetic.html?safe=1`.
- **Martwe miejsca:** `python engine/deadcheck.py "songs/<piosenka>/<Nazwa>.mp4"` szuka odcinków dłuższych niż
  4 s (`--gap`) bez wyraźnej zmiany w obrazie (nowe słowo, cięcie, zbliżenie). Ciągły ruch, np. przesuwający się
  świat, nie liczy się jako zmiana. To heurystyka: zgłoszone miejsca obejrzyj. `--plot` pokazuje krzywą zmian.
- **Fragment:** `node render.js "songs/<piosenka>/kinetic.html" --from 32 --to 52`. Wycinki mają automatycznie
  wyciszanie dźwięku na początku i końcu (0,05 s / 0,4 s, `--afade in,out`, `--afade 0` = bez).

## Zmiany w silniku: zasady

1. **Tylko dokładamy.** Nowe wejście, wyjście czy opcja dostaje nową nazwę. Istniejące zachowanie się nie zmienia,
   a domyślne wartości opcji zostają takie same.
   **Nowe globalne nazwy** (funkcje, stałe) nie mogą się powtarzać z nazwami w stronach piosenek: silnik i strona
   dzielą jedną przestrzeń nazw, a `const deco` w piosence + `deco` w silniku = błąd i pusta strona.
   Przed dodaniem sprawdź: `grep -rlw nazwa songs --include=*.html` (musi nic nie znaleźć).
   Z tego powodu w silniku są `decor`, `wordSeq`, `fogLayer`, a nie `deco`, `seq`, `fog` ze starych piosenek.
2. **Po każdej zmianie:** `python engine/regress.py`. Renderuje każdą piosenkę na silniku (20 klatek)
   i porównuje piksel po pikselu z `engine/baseline/`. Musi być „OK”.
   Wzorce nie są w gicie (44 MB, generowane). Na nowym komputerze albo po ich utracie: przełącz się na ostatni
   commit, w którym piosenki wyglądały dobrze, i uruchom `--update`.
   Jeśli zmiana wyglądu gotowej piosenki była zamierzona: `python engine/regress.py --update`.
   Tylko jedna piosenka (np. po poprawce w jej stronie): `--only <folder>`, np. `--update --only carbon_debs`.
   Zrzuty robi `engine/shoot.js` (używa go też `sheet.py`): jeden Chrome na całe sprawdzenie, każda strona wczytana
   raz, klatki rysowane przez `renderAt(t)`, kilka stron naraz (`--tabs 4`). Ok. 6–7 s na stronę; wynik jest
   powtarzalny co do piksela (rysowanie programowe, pełne przerysowanie przed każdą klatką, zrzut w pełnej
   rozdzielczości). Nie zmieniaj tego na zmniejszanie zrzutu w Chrome: taki zrzut różni się trochę między przebiegami.
3. **Większa przebudowa,** która zmienia działanie istniejących rzeczy: nowy folder `engine/v2/`; stare piosenki
   zostają na `engine/` (v1).
4. Nowa piosenka na silniku: po zaakceptowaniu przez autora uruchom `regress.py --update`, żeby dodać ją do wzorców.
