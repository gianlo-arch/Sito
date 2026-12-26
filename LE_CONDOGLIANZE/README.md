# LE CONDOGLIANZE

Cortometraggio di 120 secondi, costruito interamente in codice: scene, attori, luci, pittura, voci, rumori, musica e montaggio.
Nessun generatore video. `main.py` ricostruisce tutto.

## Ricostruire il film
```bash
python3.13 -m venv venv && . venv/bin/activate
pip install bpy==5.3.1 numpy scipy opencv-python-headless pillow OpenEXR soundfile pyloudnorm numba mido piper-tts pyworld fonttools sherpa-onnx onnx
apt install ffmpeg fluidsynth fluid-soundfont-gm fonts-gfs-didot fonts-oldstandard
python main.py                      # tutto; si può interrompere e riprendere in qualunque momento
python main.py render S20 S22       # solo alcune inquadrature
python main.py print S20 && python main.py join
```

Il film di `final/` è il **terzo montaggio**: riusa le inquadrature riuscite del primo e ne aggiunge altre diciassette.
```bash
python voices3.py                                    # voci e risata della terza sessione
python recut3.py sound                               # musica, rumori, missaggio
python main.py render N14 N6 && python recut3.py master     # disegni e stampa delle inquadrature che servono
python deliver.py all && python quality_control.py          # master, MP4, copia da vedere, sottotitoli, controlli
```
La colonna sonora chiede gli strumenti registrati VSCO 2 CE e VCSL (CC0): il percorso sta in `orchestra.py`.

Servono anche i dati CC0 di MakeHuman / MPFB2 (corpi) e le voci Piper italiane: i percorsi stanno in `config.py` e `characters.py`.
Variabili: `LC_JOBS` processi, `LC_MEM` memoria in GB, `LC_PCT` dimensione dell'esposizione, `LC_SPP` campioni.

## Come funziona
| Reparto | File |
|---|---|
| Testo e tempi | `screenplay.py`, `timeline.py` |
| Luoghi | `environment.py`, `architecture.py`, `automobile.py`, `props.py` |
| Attori | `characters.py`, `cast.py`, `wardrobe.py`, `grooming.py`, `skinmaps.py`, `surfaces.py`, `materials.py` |
| Recitazione | `body_animation.py`, `facial_animation.py`, `physics.py`, `staging.py` (una funzione per inquadratura) |
| Fotografia | `cinematography.py`, `lighting.py`, `rendering.py` |
| Pittura e stampa | `painting.py`, `compositing.py`, `editing.py` |
| Terzo montaggio | `recut3.py`, `staging3.py`, `score3.py`, `orchestra.py`, `voices3.py`, `deliver.py` |
| Suono | `dialogue.py`, `sound_design.py`, `soundtrack.py`, `mixing.py` |
| Controllo | `quality_control.py`, `character_sheets.py`, `poster.py`, `photoset.py` |

**Lo stile.** Realismo magico italiano (Casorati, Donghi, de Chirico). Ogni fotogramma è esposto in 3D, poi ridipinto a pennellate dal grande al piccolo, che seguono le superfici. Le figure si muovono «a due»: una posa ogni due fotogrammi, tranne la corsa e lo svenimento, che sono a uno. La grana e il tremolio della pellicola restano a 24.

**La fotografia.** `photoset.py` fotografa Vittorio e Alberto insieme. La copia di Bianca è la stessa stampa tagliata a metà: nel ritaglio resta un pezzetto di manica color tabacco.

## Tempera: the whole film drawn without 3D

`tempera/` paints the same 120 seconds in the manner of Andrea del Castagno's *Portrait of a Man*: same story, clothes, places, voices and music, no Blender, no pictures. Every frame is a new drawing (2880 of them).

| file | what it is |
| --- | --- |
| `pittore.py` | the brush: tints crisp on one side and soft on the other, ramps of pigment, hair strand by strand, varnish |
| `gente.py` | Alberto, Bianca, Lidia: three-quarter and profile heads, mouths driven by the phonemes of `battute.json` |
| `mano.py`, `pose.py` | hands: a skeleton in centimetres, flesh around it, fingers that bend until they touch; then the poses |
| `mani.py`, `figure.py` | sleeves, cloth, whole figures |
| `mondo.py`, `attrezzi.py` | portico, travertine, cypresses, coffin, carnations, photographs, banknotes |
| `scene1.py`, `scene2.py` | one function per shot |
| `regia/` | six shots thought again (title, compact mirror, procession, rear-view mirror, glasses, ending); a file here replaces the first idea |
| `film.py`, `provino.py` | the edit; a screen test of one shot |

    cd tempera
    export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    python film.py still N10 0.5 stretta.png                                  # one drawing
    for i in 0 1 2 3; do python film.py frames $i 4 & done; wait              # all of them, about an hour on four cores
    python film.py join ../final/LE_CONDOGLIANZE_TEMPERA.mp4                  # with the film's own sound

The first three-second test is still in `previews/PROVA_TEMPERA_3s.mp4`.
