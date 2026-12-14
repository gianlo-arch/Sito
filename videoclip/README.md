# MY ACHILLES' HEEL — videoclip generativo in Python

## v5 — montaggio da videoclip (`make_video5.py`)

Stesso mondo della v4, ma **montato come un videoclip vero**, a partire dal ritmo del brano:

- **Griglia ritmica:** beat tracking con `librosa` (circa 161 BPM, un beat ogni 0,37 s).
  - I tagli cadono sul beat: ogni 4 beat nelle strofe, ogni 2 nei ritornelli e nell'assolo.
  - Sui riempimenti partono raffiche da 1 beat.
  - In tutto sono 384 inquadrature, con durata media di 0,73 s.
- **Ogni verso entra con un taglio, ogni parola chiave è un colpo:** stacco su un cartello
  tipografico a tutto schermo (anche fuori quadro) o su un primissimo piano della parola.
  Le parole sono agganciate alle crome e sbattono dentro in 2 fotogrammi.
- **Inserti di foto vere** in bianco e nero (vedi `CREDITS.md`): il Palazzo della Civiltà, la
  statua di Achille, navi, giostre e manichini, scelti in base alle parole del verso.
- **Niente dissolvenze né motion blur.** Ci sono tagli secchi, camera a mano e zoom d'impatto.
  All'attacco dei ritornelli c'è uno stutter in negativo, sui colpi forti fotogrammi flash
  (bianco, negativo, rosso) e nelle strofe dei light leak.
- **Pellicola 16 mm:** grana a ogni fotogramma, gate weave, flicker, polvere e graffi,
  alone rosso (halation) sulle luci, angoli arrotondati del fotogramma.

```bash
pip install numpy pillow librosa
python3 make_video5.py "My_Achilles_Heel.m4a"                       # ~15 min con 4 core
python3 make_video5.py "My_Achilles_Heel.m4a" --stills 24,96.4,156.4  # anteprime in stills5/
```

## v4 — «Il palazzo della canzone» (`make_video4.py`)

Un **lyric video in cui le parole sono l'architettura**. Niente 3D: solo grafica piatta,
tipografia e luce, come una stampa.

- **50 archi, 50 versi.** La facciata razionalista ha 10 × 5 archi, tanti quanti i versi
  del brano. Ogni verso viene *scolpito* nel suo arco nell'istante in cui è cantato, parola
  per parola, con la polvere dello scalpello. La camera salta da un arco all'altro con
  panoramiche a frusta e motion blur, con colpi di zoom sulla cassa. A fine riga torna a
  capo come una macchina da scrivere.
  Alla fine si allontana: tutta la canzone è diventata un monumento. Poi gli archi si
  spengono uno a uno e resta acceso solo il tallone, l'ultimo arco in basso a destra.
- **Una meridiana.** Il sole attraversa la canzone: alba, mezzogiorno, un timelapse fino
  al tramonto e alla notte (*Nights crawl sideways*), poi di nuovo l'alba (*The sea calls
  every morning*). Le ombre lunghe alla De Chirico tagliano gli archi e le lettere cambiano
  colore da sole quando attraversano la linea d'ombra: inchiostro sulla luce, avorio nel buio.
- **Parole che fanno quello che dicono:**
  - *dust* si sbriciola nel vento, *soft* si scioglie, *thunder* trema e lampeggia.
  - *grass* germoglia, *the sky bends* si piega, *sideways* striscia di lato.
  - *the sea* ondeggia, *running barefoot* corrono, *its shape* si scompone.
  - *heel* viene trafitta da una freccia rossa e sanguina.
  - *NAME* esplode a tutto schermo, *holy* ha l'aureola.
  - *breaks* si spezza con una giuntura d'oro.
- **Kintsugi.** Da *breaks* e *break* partono crepe d'oro che attraversano il muro (evitando
  gli archi) fino alla fine del brano.
- **Fellini.** Di notte gli archi scolpiti si accendono come un transatlantico. All'alba
  attraverso gli archi si vede un mare di plastica a strisce. Nell'assolo la facciata diventa
  un equalizzatore (colonne = bande di frequenza) e dietro gli archi passa una nave illuminata.
- **De Chirico.** Ombre lunghe, cieli verdi, una bambina col cerchio che attraversa la piazza.
- **Tipografia futurista** (parole in libertà): Bebas Neue per le parole piene, Abril
  Fatface per quelle chiave, Cormorant corsivo per le parole di collegamento, Italiana per
  l'iscrizione sull'attico.

```bash
python3 make_video4.py "My_Achilles_Heel.m4a"                       # ~20-25 min con 4 core
python3 make_video4.py "My_Achilles_Heel.m4a" --stills 21,95,156.4  # anteprime PNG in stills4/
```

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
  Italiana, Cormorant Garamond, Abril Fatface, Bebas Neue.
