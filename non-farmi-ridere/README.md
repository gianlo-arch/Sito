# Non farmi ridere

Un quadro che si muove a tempo con la canzone. È tutto codice: nessuna immagine esterna, nessun modello 3D, nessun generatore di immagini.

**L'idea.** C'è un solo insieme di pennellate per tutta la canzone. A ogni cambio di scena ogni pennellata si trova un posto nel quadro successivo, il più vicino possibile per posizione e colore: così una forma si scioglie e diventa l'altra. Due persone minuscole restano ferme e serie, le loro ombre giganti ridono. La risata è un'onda d'urto che sposta il colore.

**Dodici.** Dodici spicchi di limone, dodici finestre, dodici ore, dodici tasti, dodici petali: è sempre lo stesso corpo con dodici parti. L'abito di lei e il cappotto di lui cambiano forma a tempo, e il cappotto alla fine diventa un treno e parte.

**Il quadro è un oggetto.** La tela sta in uno studio giallo e la camera le gira intorno. Le pennellate in volo hanno profondità, dove lui manca la tela è tagliata e si vede lo studio dietro. All'inizio davanti alla tela ci sono due persone, alla fine una.

## Guardarlo

La pagina usa moduli JavaScript, quindi va aperta da un server e non con un doppio clic:

```sh
cd non-farmi-ridere && python3 -m http.server 8000
```

Poi apri `http://localhost:8000`. Serve un browser con WebGL2. La prima volta calcola i passaggi, ci vuole qualche secondo.

La canzone non è nel repository, che è pubblico: metti il file `non-farmi-ridere.m4a` in questa cartella.

## I file

| File | Che cosa fa |
| --- | --- |
| `regia.js` | Che cosa succede a ogni istante: scene, luci, inquadrature, passaggi |
| `dodici.js` | Il corpo con dodici parti e tutte le sue forme |
| `figure.js` | Il disegno delle ombre, dei volti, dell'occhio e delle persone |
| `scena.glsl.js` | Muro, campo, mare, cielo e luce |
| `pittura.glsl.js` | Pennellate, onde della risata, tela, studio, rilievo del colore |
| `motore.js` | Tiene insieme il tutto e decide dove va ogni pennellata |
| `battiti.js` | I battiti della canzone |
| `esporta.mjs` | Esporta i fotogrammi per il video (richiede Playwright) |

Per cambiare i colori modifica `LUCE` in `regia.js`; per spostare un cambio di scena modifica `INIZIO` (numeri di battito); `CAOS` decide se un passaggio si scioglie (0) o esplode (1).
