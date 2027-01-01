# Produkcja filmu

Wszystko działa lokalnie i za darmo. `S` to katalog tego skilla.

```
bash S/scripts/setup.sh                      # raz na sesję: kontrola wymowy i głos zapasowy z npm
bash S/scripts/setup_vox.sh                  # raz na sesję: główny głos VoxCPM2 (3,5 GB, ok. 5 min)
python3 S/scripts/make.py nowy FILM          # nowy katalog z szablonem
python3 S/scripts/make.py glos FILM          # lektor + dokładne czasy
python3 S/scripts/make.py podglad FILM       # podglad.jpg: 2 kadry na scenę
python3 S/scripts/make.py podglad FILM 3.2 7 # wybrane sekundy
python3 S/scripts/make.py film FILM          # dźwięk, render, miks, kontrola słów
```

Kolejność: `story.json` → `glos` → `scenes.js` → `podglad`, popraw, powtórz → `cues.json` → `film`. Pełny render rób raz, po obejrzeniu podglądu. Trwa zwykle 1-3 minuty, więc ustaw długi limit czasu.

## Głos główny: VoxCPM2

Licencja Apache-2.0, użycie komercyjne dozwolone. Gra emocje: krzyk, szept, ironię. W story.json:

```json
{"glos":"vox","tail":1.5,
 "voice":{"ref":"opowiadacz.wav","styl":"amused storyteller, lively, clear natural phrasing","tempo":1.26},
 "voices":{"SG":{"ref":"sierzant.wav","styl":"shouting angrily, booming","tempo":1.05,"kolor":"#ffa07a"}},
 "lines":[{"id":"h1","who":"SG","say":"Baczność!","cap":["BACZNOŚĆ!"],"styl":"angry hushed whisper"}]}
```

- `ref`: próbka głosu postaci z assets/glosy albo z katalogu filmu. Ta sama próbka = ten sam głos w każdym filmie. Opowiadacz jest stały, to głos kanału.
- `styl`: wskazówka aktorska po angielsku, osobna dla każdej ważnej kwestii. Nie zostawiaj całego filmu na jednym stylu.
- `tempo` przyspiesza bez zmiany wysokości, `pitch` zmienia wysokość, `seed` w kwestii daje nowe nagranie tego samego tekstu. `kolor` barwi napisy postaci.
- Nowa postać: `voxcpm2-cli --cpu --seed N -t "(opis głosu po angielsku)Dwa, trzy polskie zdania." -o probka.wav base.gguf acoustic.gguf`, 3 wersje, wybierz zrozumiałą i wyrazistą. Opisuj wymyśloną postać. Nigdy nie klonuj głosu prawdziwej osoby.
- Liczenie: ok. 30-50 s na jedno nagranie kwestii, film zwykle 25-45 minut. Uruchamiaj `glos` w tle (nohup) i sprawdzaj log; przerwane wznawia się samo. Nie uruchamiaj wtedy renderu, bo zabraknie pamięci.
- Gdy setup_vox.sh nie działa (zablokowany huggingface.co), usuń `"glos":"vox"`, użyj `sid` z Supertonic i napisz o tym Hani.

Usta postaci: w scenes.js `usta()` zwraca 0-1 z głośności głosu, `kto()` daje id trwającej kwestii. Otwieraj usta tylko mówiącej postaci.

## story.json

```json
{"title":"Nazwa pliku","voice":{"sid":5,"speed":1.13},"tail":0.55,
 "lines":[{"id":"a1","say":"Tekst dla lektora.","cap":["PIERWSZY NAPIS","DRUGI|*WAŻNE*"],"gap":0.2,"speed":1.0,"gain":2,"hot":true}]}
```

- Jedna kwestia to jedno krótkie zdanie albo dwa bardzo krótkie. Dzięki temu cięcia trafiają co do klatki.
- `cap`: `|` łamie wiersz, `*słowo*` robi żółte. Napis skraca kwestię, nie powtarza jej w całości. Położenie: `{"t":"TEKST","y":1480}`.
- `hot` = okrzyk, `gain` w dB (szept -2, krzyk +2,5), `speed` poniżej 1 zwalnia przed puentą, `gap` to cisza po kwestii. Przed największym zwrotem daj 0,4-0,75 s ciszy.
- **Interpunkcja.** Każde zdanie nagrywa się osobno i dostaje pauzę po znaku: kropka 0,24 s, wykrzyknik 0,20 s, pytajnik 0,28 s, wielokropek 0,34 s. Pisz normalne zdania ze znakami, po jednym napisie w `cap` na zdanie, a napisy zmienią się razem z lektorem. Nie skracaj filmu kosztem pauz ani tempem powyżej 1,30: wykreśl zdanie. Gdy bardzo krótki okrzyk („Nic!”) wychodzi niewyraźnie osobno, dodaj kwestii `"calosc":1` i `"cisza":0.35`: nagra się razem, z naturalną pauzą. „PYTANIE BEZ INTONACJI” w wyniku oznacza, że trzeba nagrać je ponownie (`seed`). „ŹLE SŁYCHAĆ: słowo” oznacza błąd wymowy: zmień `seed`, a potem słowo. Kwestia może mieć własne `ref`, np. spokojną próbkę tej samej postaci.
- `check`: tekst do porównania, gdy zapis fonetyczny w `say` różni się od pisowni.
- Kwestia oznaczona „SPRAWDŹ” ma niewyraźną wymowę. Zmień szyk lub słowo. Ujęcia są zapamiętane, więc zmiana jednej kwestii nie nagrywa reszty.

Głos zapasowy Supertonic (`sid`): 5 męski żywy (domyślny) · 9 męski niski · 7 męski spokojny · 0 kobiecy · 1 kobiecy wysoki. Głos domyślny zostaje, dopóki użytkownik nie wybierze innego. Model Supertonic 3 ma licencję OpenRAIL-M, która dopuszcza użycie komercyjne. Bez podszywania się pod kogokolwiek.

## scenes.js

`scene('id_kwestii', (t,d,m)=>{...}, (t,d,m)=>[zoom, x, y, wstrząs])` - scena zaczyna się razem z kwestią i trwa do następnej sceny. `t` to sekundy od początku sceny, `d` jej długość, `m('a7')` chwila rozpoczęcia innej kwestii. Dzięki temu nie wpisujesz czasów na sztywno.

Płótno 1080×1920. Napisy zajmują pas y≈1360-1600, środek x=510. Bohatera trzymaj między y=250 a 1330. Prawy brzeg (x>950) i dół (y>1650) zasłania interfejs YouTube.

Narzędzia z `engine.js`:

- kształty: `el` elipsa, `po` wielokąt i krzywe, `at` przesunięcie/skala/obrót, `txt` napis, `bg` gradient tła,
- gotowe: `eye`, `body` (ludzik z chodem i własną głową), `burst` (dymek okrzyku), `tree`, `house`, `rays`, `fall` (deszcz, śnieg, liście, pył),
- ruch: `p(t,a,b)` postęp, `ez` łagodnie, `out` hamowanie, `back` ze sprężyną, `R(i)` stały los, `L(a,b,k)` przejście.

Zasady rysowania:

- Najpierw jedna funkcja na bohatera, z parametrami miny, spojrzenia i pozy. Dopiero potem sceny.
- Coś zawsze się rusza: oddech, oczy, chód, opad, kamera.
- Mieszaj plany: zbliżenie oczu, cały plan, widok z góry, ciemność z jednym światłem, licznik, mapa, przekrój. Ten sam plan najwyżej dwa razy z rzędu.
- Mocny moment: zmiana całego tła + `burst` albo uderzenie dźwięku. Wstrząs kamery: najwyżej 4 piksele, do 0,3 s, jeden lub dwa razy w filmie, nigdy w pierwszych 3 sekundach i nigdy sterowany głosem (silnik to ogranicza).
- **Bez dubli.** Tekst w rysunku (`txt`, `burst`) nie może powtarzać słów ani liczb z napisu na dole. Albo pokazuje go scena (wtedy napis w `cap` ustaw na `""`), albo napis. `podglad` wypisuje duble, a `film` zatrzymuje się, dopóki są.
- Bez losowości spoza `R`, bo każda klatka jest rysowana osobno.
- Usuń z szablonu lampę i sąsiada.

## cues.json

```json
{"music":[{"from":"a1","to":"a5","mode":"p"}],
 "fx":[{"at":"a3","dt":0.2,"name":"boom","g":0.9},{"at":"a4","name":"step","n":4,"every":0.3,"g":0.4,"args":{}}]}
```

- `mode`: `p` skradanie, `t` napięcie, `h` pościg. Koniec filmu to `"to":"KONIEC"`. Przed puentą zostaw ciszę.
- Efekty: whoosh, boom, hit, pop, bell, tick, step, riser, heart, wind, splash, creak, squeak, growl, crackle. Świst przy zmianie sceny dodaje się sam.
- Własny dźwięk: funkcja w `FILM/moje_dzwieki.py` zwracająca tablicę próbek (dostępne `np`, `SR`, `T`, `nz`, `bp`, `lp`).
- Nie używaj cudzej muzyki ani nagrań.

## Gdy coś nie działa

- `setup.sh` nie pobiera głosu: npm jest zablokowany. Zrób film z napisami i dźwiękiem, powiedz wprost, że brakuje lektora, i podaj narrację do nagrania.
- Brak przeglądarki do rysowania: `python3 -m playwright install chromium`.
- Nie udawaj gotowego filmu, jeśli powstał tylko scenariusz.

## Dłuższe filmy (poziome) i miniatury

- W `story.json` dodaj `"format": "16:9"`. Obraz ma wtedy 1920×1080, `W`, `H`, `CX`, `CY` i `PO` (true) są dostępne w scenes.js, środek kamery to 960,540.
- Napisy w poziomie leżą na y≈920–1000. Bohatera trzymaj między y 80 a 860; `body()` ma ok. 800 px, więc zwykle skala 0.7–0.9 i stopy na y≈1000.
- Zmiana obrazu co 3–6 s, co 60–90 s nowy rozdział z inną paletą. Ta sama scena nie może wrócić bez zmiany.
- `python3 make.py miniatura KATALOG`: rysuje `window.thumb` z pliku `miniatura.js` (układ 1920×1080) i zapisuje `miniatura.jpg` 1280×720. Zasada: jedna wielka twarz lub przedmiot, 2–4 słowa, mocny kontrast, czytelne przy szerokości 160 px. Prawy dolny róg zostaje pusty (tam YouTube pokazuje czas).
- Głos: ten sam opowiadacz VoxCPM2, ale z `"proby":1` w story.json. Minuta narracji liczy się ok. 15 minut, więc nagrywaj w tle i w etapie 2.
- `podglad` przy długim filmie wywołuj z wybranymi sekundami, po ok. 20 klatek naraz.
- Film powyżej 90 MB zmniejsza się sam (limit GitHuba to 100 MB). Renderuj z limitem czasu 600000 ms, a dłuższe filmy w tle.
