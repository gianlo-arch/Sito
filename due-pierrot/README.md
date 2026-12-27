# Due Pierrot

La storia d'amore di due Pierrot che corrono dentro mondi dipinti, a tempo con «Non farmi ridere» di giansenista. È tutto codice: nessuna immagine esterna, nessun modello 3D, nessun generatore di immagini.

**Loro.** Lui ha la calotta nera, i bottoni neri e le ombre blu. Lei ha il cono bianco, i bottoni rossi e le ombre rosa. Sotto il costume c'è uno scheletro che corre con gli angoli di anche, ginocchia e caviglie di una corsa vera; maniche, casacca e cappello lo seguono in ritardo.

**La pittura.** Ogni mondo è una scena tridimensionale calcolata che nessuno vede mai: serve da modello a un pittore di pennellate curve, che seguono la forma e viaggiano con la materia. Sulle figure il pittore prende un pennello più fine. L'aria è quella di Munch e De Chirico, le composizioni sono originali.

## La storia

| Battito | Scena |
| --- | --- |
| 0 | Il pontile: lui corre sotto un cielo di sangue, un altro pontile si avvicina |
| 9 | I portici: lei corre nella luce, e in ogni arco le corre accanto l'ombra di lui |
| 17 | Il nastro: la stessa strada, lui su una faccia e lei sull'altra |
| 25 | Il treno: si saltano i vuoti tra i vagoni |
| 31 | Il bosco: i tronchi li nascondono e li mostrano |
| 38 | Il giro: le mani nelle mani, ognuno visto dagli occhi dell'altro |
| 46 | Il pianeta: così piccolo che la loro corsa lo fa girare |
| 54 | Il gigante: lei corre sul petto di lui |
| 62 | La facciata: la strada è in piedi, le finestre si accendono |
| 69 | L'onda nera |
| 76 | Lo strappo: la terra si apre, il salto resta sospeso nel silenzio |
| 84 | La caduta |
| 92 | La lacrima: lei è dentro il pianto di lui |
| 100 | L'ombra: lui è solo, la sua ombra no |
| 108 | I quadri: lui corre dentro le cornici, e ne esce |
| 115 | Il volo: si trovano a mezz'aria, dentro il sole |
| 124 | La ruota: ogni stanza un istante della loro corsa |
| 133 | Il bacio: due bianchi diventano uno |

## Guardarlo

La pagina usa moduli JavaScript, quindi va aperta da un server e non con un doppio clic:

```sh
cd due-pierrot && python3 -m http.server 8000
```

Poi apri `http://localhost:8000`. Servono WebGL2 e una buona scheda grafica: sui computer lenti il video esportato è molto più fluido.

La canzone non è nel repository, che è pubblico: metti il file `non-farmi-ridere.m4a` in questa cartella.

## I file

| File | Che cosa fa |
| --- | --- |
| `regia.js` | Quale scena a quale battito, dove corrono, la macchina da presa |
| `pierrot.js` | Lo scheletro: corsa, passo, salto, mani che si tengono, abbraccio |
| `pierrot.glsl.js` | Il costume e i volti |
| `mondi.glsl.js` | I diciotto mondi: forme, luci e colori |
| `pittura.glsl.js` | Le pennellate, i contorni, il rilievo del colore e la tela |
| `motore.js` | Tiene insieme il tutto |
| `firma.js` | La firma scritta a mano |
| `battiti.js` | I battiti della canzone |
| `esporta.mjs` | Esporta i fotogrammi per il video (richiede Playwright) |

Per spostare un cambio di scena modifica `da` (numero di battito) in `regia.js`; per cambiare i colori di un mondo modifica la sua parte `@MAT` in `mondi.glsl.js`.
