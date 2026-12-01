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

## Budowanie scen

- `scene(start, end, bgClass, exit, {revealAt})`: `exit`: `'up'`, `'left'`, `'down'`, `'feed'` albo `null`.
  `'feed'` = przewijanie jak w telefonie: scena odjeżdża prosto w górę, a następna wjeżdża razem z nią od dołu
  (następna scena powinna zaczynać się dokładnie w `end` tej sceny; długość przejścia: `sceneExit`).
  Scena ma `s.bg` (tło, nie rusza się z kamerą) i `s.content` (słowa i efekty, rusza się z kamerą).
- `wd(s, l, w, html, o)`: słowo z tekstu: wchodzi na `T(l,w)` i pulsuje, dopóki jest śpiewane.
- `word(s, t0, html, o)`: dowolny element (dekoracja, kształt): `o.el = div('')` + `o.css`.
- `letters(s, t0, text, o)`: słowo z osobno animowanych liter:
  - `ransom:true`: litery wycinane z gazet (`K.ransom`), `seed` do losowania,
  - `lanim`: `'slam'`, `'pour'` (spadają z odbiciem), `'pop'`, `'type'` (maszyna do pisania),
  - `delay: i => sekundy`, `stagger`, `lcls` (klasa liter).
- `fxEl(s, html)` + `fx.push(t => {...})` + `place(el,x,y,rot,scale)`: własne efekty liczone z czasu
  (samolot, robaki, bąbelki, auta). Używaj `rnd(seed)`, nigdy `Math.random()`.

### Opcje elementu `o`

`x` (domyślnie 540, środek), `y`, `size` (px), `font` (klasa, domyślnie `anton`), `cls`, `color`, `css`, `rot`,
`maxw` (domyślnie 920; szersze słowo zostanie zmniejszone), `z`, `t1` (zniknij w chwili t1), `grow`
(czas dla `growX`/`growY`), `focus` (czy kamera ma na nie patrzeć; domyślnie słowa ≥ `cam.focusSize`),
`update(it, lt, t)` (własna animacja co klatkę).

### Wejścia `enter`

`slam` (domyślne, uderzenie z przeskalowaniem) · `pop` · `drop` (spada z góry z odbiciem) · `slideR` (wjazd z prawej) ·
`stamp` (pieczątka) · `cut` (miga i jest) · `wipe` (odsłania się od lewej) · `growX` / `growY` (rysuje się kreska) · `none`.

### Wyjścia `exit: {type, at, dir}`

`fall` (odpada jak naklejka) · `float` (odpływa w górę i znika) · `erase` (ścierane od lewej) ·
`crumple` (zgniecione i wyrzucone) · `scatter` (tylko `letters`: litery się rozsypują). `dir`: ±1, kierunek.

## `kineticStart({hits, flashes, beatAmp})`: na końcu

- `hits`: `[[czas, siła], ...]`: dodatkowe wstrząsy kamery (beaty są dodawane automatycznie),
- `flashes`: `[czas, ...]`: błyski,
- `beatAmp`: `s => 3+7*s`: siła wstrząsu dla beatu o sile `s`.

Strona obsługuje `?t=12.5` (start od 12,5 s) i `?render=1&t=12.5` (pełny kadr bez odtwarzacza, do zrzutów i renderu).
`window.renderAt(t)` i `window.ready` są dla renderu klatka po klatce.

## Zmiany w silniku: zasady

1. **Tylko dokładamy.** Nowe wejście, wyjście czy opcja dostaje nową nazwę. Istniejące zachowanie się nie zmienia,
   a domyślne wartości opcji zostają takie same.
2. **Po każdej zmianie:** `python engine/regress.py`. Renderuje każdą piosenkę na silniku (20 klatek)
   i porównuje piksel po pikselu z `engine/baseline/`. Musi być „OK”.
   Jeśli zmiana wyglądu gotowej piosenki była zamierzona: `python engine/regress.py --update`.
   Tylko jedna piosenka (np. po poprawce w jej stronie): `--only <folder>`, np. `--update --only carbon_debs`.
3. **Większa przebudowa,** która zmienia działanie istniejących rzeczy: nowy folder `engine/v2/`; stare piosenki
   zostają na `engine/` (v1).
4. Nowa piosenka na silniku: po zaakceptowaniu przez autora uruchom `regress.py --update`, żeby dodać ją do wzorców.
