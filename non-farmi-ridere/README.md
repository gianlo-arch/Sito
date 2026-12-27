# Non farmi ridere

Un quadro che si muove a tempo con la canzone. È tutto codice: nessuna immagine esterna, nessun modello 3D, nessun generatore di immagini.

**L'idea.** C'è un solo insieme di pennellate per tutta la canzone. Non ci sono tagli di montaggio: a ogni cambio di scena le pennellate si staccano dalla tela, volano e si ricompongono nel quadro successivo. Due persone minuscole restano ferme e serie, le loro ombre giganti ridono. La risata è un'onda d'urto che sposta il colore. Quando lui se ne va si porta via la sua pittura, e sul muro resta la tela nuda con la sua forma.

## Guardarlo

La pagina usa moduli JavaScript, quindi va aperta da un server e non con un doppio clic:

```sh
cd non-farmi-ridere && python3 -m http.server 8000
```

Poi apri `http://localhost:8000`. Serve un browser con WebGL2. 

La canzone non è nel repository, che è pubblico: metti il file `non-farmi-ridere.m4a` in questa cartella.

## I file

| File | Che cosa fa |
| --- | --- |
| `regia.js` | Che cosa succede a ogni istante: scene, luci, inquadrature, passaggi |
| `figure.js` | Il disegno delle ombre e delle persone |
| `scena.glsl.js` | Muro, campo, cielo e luce |
| `pittura.glsl.js` | Pennellate, onde della risata, tela nuda, rilievo del colore |
| `motore.js` | Tiene insieme il tutto e decide dove va ogni pennellata |
| `battiti.js` | I battiti della canzone |
| `esporta.mjs` | Esporta i fotogrammi per il video (richiede Playwright) |

Per cambiare i colori modifica `LUCE` in `regia.js`; per spostare un cambio di scena modifica `TAGLI`.
