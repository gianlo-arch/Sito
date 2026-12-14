# MY ACHILLES' HEEL — videoclip generativo in Python

## v3 — mondo raymarchato (`make_video3.py` + `raymarch/world.frag`)

Il mondo è un unico shader GLSL: architetture descritte da funzioni di distanza (SDF),
illuminate con ombre morbide vere, occlusione ambientale, nebbia, riflessi, luminarie
e riflettori volumetrici. Python fa la regia (camera 3D con tagli sui colpi di cassa,
carrellate nei portici, voli attraverso gli archi, orbite), anima il mondo sul testo
(l'erba su *"Think grass"*, lo spazio che si piega su *"Even the sky bends"*, l'oro che diventa
carne, le crepe d'oro kintsugi su *"everything that breaks"*), post-produce (bloom,
aberrazione cromatica sui colpi, grana) e scrive i testi parola per parola.
Lo shader gira su Chromium headless (WebGL2/SwiftShader) via Playwright, 4 processi in parallelo.

```bash
pip install numpy pillow playwright
python3 make_video3.py "My_Achilles_Heel.m4a"            # ~25 min su 4 core
python3 make_video3.py "My_Achilles_Heel.m4a" --stills 30,100,225
```

Mondi: piazza metafisica (portico infinito, torre rossa, treno all'orizzonte) · Colosseo quadrato
attraversabile · arena circense di archi con testa d'oro · mare di Amarcord con transatlantico ·
architettura frattale razionalista (assolo) · manichini con crepe d'oro · finale notturno con fuochi.

---

## v1 — versione disegnata (`make_video.py`)

Un sogno metafisico in otto quadri: le piazze di **De Chirico** (ombre lunghe, arcate,
torre rossa, treno all'orizzonte, manichini), le griglie del **Razionalismo italiano**
(il "Colosseo quadrato" dell'EUR, le proporzioni auree di Terragni) e il mondo di
**Fellini** (la parata circense di *8½*, il transatlantico nella notte e il mare di plastica di *Amarcord*, la "Fine").

| tempo | quadro | idea |
|---|---|---|
| 0:00 | titoli | griglia aurea che si disegna, apertura a forma d'arco |
| 0:18 | I · La piazza | piazza metafisica al tramonto, ombre che si allungano |
| 1:02 | II · Il palazzo | Colosseo quadrato: gli archi si accendono a tempo; *"Think grass"* fa crescere l'erba, *"Even the sky bends"* piega il cielo |
| 1:32 | III · Il circo | parata felliniana attorno al tallone d'oro trafitto dalla freccia; *"All my gold turned soft and real"* trasforma l'oro in carne |
| 2:09 | IV · Il mare | cambio di ritmo: transatlantico illuminato, mare di plastica, barche di spettatori |
| 2:37 | V · La notte | il palazzo di notte con luci, parata e riflettori |
| 3:01 | VI · L'assolo | tunnel infinito di archi a tempo + palazzo specchiato a caleidoscopio |
| 3:35 | VII · I manichini | manichini dechirichiani con crepe d'oro (kintsugi): *"what still breathes inside the break"* |
| 3:55 | VIII · Finale | piazza di notte, luminarie, fuochi d'artificio sui colpi di cassa, "Fine" |

Tutto è sincronizzato con la musica: il programma analizza l'audio (inviluppo, bassi,
onset) e usa i colpi per accendere archi, lampadine, riflettori, coriandoli e fuochi.

I **sottotitoli** vengono dalla traccia di testo sincronizzata contenuta nel file `.m4a`:
sono impressi nella banda nera in basso (in oro le righe del ritornello) e sono anche
inclusi come traccia attivabile nell'mp4 e come file `.srt` separato.

## Uso

```bash
pip install numpy pillow          # serve anche ffmpeg nel PATH
python3 make_video.py "My_Achilles_Heel.m4a"                 # 1280x720, ~7 min con 4 core
python3 make_video.py "My_Achilles_Heel.m4a" --hd            # 1920x1080
python3 make_video.py "My_Achilles_Heel.m4a" --stills 10,100,190   # solo anteprime PNG
python3 make_video.py "My_Achilles_Heel.m4a" --start 90 --end 120  # solo un tratto
python3 make_video.py "My_Achilles_Heel.m4a" --srt testi.srt       # tempi dei testi corretti a mano
```

## Licenze

- **Immagini**: interamente generate dal codice (nessuna immagine di terzi, nessuna opera
  protetta): puoi riutilizzarle liberamente.
- **Font** (cartella `fonts/`, da Google Fonts, SIL Open Font License 1.1):
  Italiana e Cormorant Garamond.
