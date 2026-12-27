# La Soglia

Scena 3D originale e animazione di 10 secondi (240 fotogrammi, 24 fps, formato 4:5), costruita interamente in modo procedurale in Blender: nessuna texture o modello esterno.

Un anello monumentale color corallo in un campo di grano e fiori lilla, una scala sospesa che lo attraversa e finisce nel vuoto, una figura che sale verso la luna.

## File

| File | Contenuto |
| --- | --- |
| `la-soglia.blend` | La scena, pronta da aprire in Blender 5.x |
| `build_scene.py` | Lo script che genera la scena da zero |
| `render.py` | Render da riga di comando, riprende dai fotogrammi mancanti |
| `la-soglia.mp4` | Il video finale |
| `la-soglia.png` | Fermo immagine 1080x1350 |

## Cosa si muove

- **Grano e fiori**: oltre 110.000 ciuffi istanziati con Geometry Nodes (`Vento sul campo`), piegati da onde di vento.
- **Figura**: camminata sui gradini calcolata fotogramma per fotogramma, sciarpa animata con Geometry Nodes.
- **Sole**: ruota di 30 gradi, l'ombra gira come su una meridiana.
- **Luna, nuvole, camera**: la luna sale dentro l'anello, le velature scorrono, la camera avanza lentamente.

## Comandi

```bash
blender --background --python build_scene.py        # rigenera la-soglia.blend
blender la-soglia.blend                             # poi Render > Render Animation
```

Con il modulo Python (`pip install bpy`):

```bash
python build_scene.py
python render.py la-soglia.blend render --frames 1-240 --size 720x900 --samples 8
```

Le impostazioni salvate nel file sono 1080x1350 a 96 campioni. Il video qui incluso è renderizzato a 720x900 con 8 campioni e denoise, poi portato a 1080x1350.

## Parametri utili

In cima a `build_scene.py`: `YAW` (rotazione dell'anello), `R_OUT` / `R_IN` / `DEPTH` (proporzioni), `STEPS` e `STAIR_FRONT` (scala), `WIND` (direzione del vento), `SECONDS` (durata).
