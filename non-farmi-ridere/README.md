# Non farmi ridere

Un film dipinto, a tempo con la canzone di giansenista. È tutto codice: nessuna immagine esterna, nessun modello 3D, nessun generatore di immagini.

**L'idea.** Una risata trattenuta che prima preme, poi scappa, poi si spegne. Diciannove mondi in 67 secondi, ognuno con la sua materia, la sua scala, la sua luce e la sua inquadratura. Nessuno torna, tranne alla fine: dietro le finestre di un palazzo sono ancora tutti vivi, e le luci si spengono una alla volta.

**I colori.** Come se Munch e De Chirico lavorassero con i pittori di oggi: ocra, verde veronese, rosso sangue, blu di Prussia, ombre lunghe nero-verdi, contorni disegnati col pennello scuro e un solo colore acido per scena.

**La pittura.** Ogni mondo è una scena tridimensionale calcolata, che nessuno vede mai: serve solo da modello. Un pittore la ridipinge a ogni istante con migliaia di pennellate curve che seguono la forma, viaggiano con la materia e muoiono sotto altre pennellate. I cambi di scena sono pennellate del mondo nuovo che si posano su quello vecchio.

## Le scene

| Battito | Mondo |
| --- | --- |
| 0 | La gola di gradini e la stoffa rossa |
| 5 | Il ventaglio di carta che si apre sopra di noi |
| 9 | La chiocciola senza fondo |
| 12 | I sipari |
| 17 | La città arrotolata su sé stessa |
| 25 | La piazza vuota e le sfere che rimbalzano |
| 31 | Il pennello grande come un palazzo |
| 38 | Dentro l'onda |
| 46 | Il labirinto che cambia gravità |
| 54 | Il lungarno: archi e riflessi che fanno cerchi |
| 62 | I papaveri visti dall'erba |
| 69 | Le lastre che si passano la caduta |
| 76 | La crosta che si spacca |
| 83 | Le candele e il soffio |
| 95 | La tavola che si divide |
| 105 | I due profili |
| 115 | Le campane |
| 124 | La domenica al mare, vista da un'altalena |
| 133 | Le finestre, e buona notte |

## Guardarlo

La pagina usa moduli JavaScript, quindi va aperta da un server e non con un doppio clic:

```sh
cd non-farmi-ridere && python3 -m http.server 8000
```

Poi apri `http://localhost:8000`. Servono WebGL2 e una buona scheda grafica: sui computer lenti il video esportato è molto più fluido.

La canzone non è nel repository, che è pubblico: metti il file `non-farmi-ridere.m4a` in questa cartella.

## I file

| File | Che cosa fa |
| --- | --- |
| `regia.js` | Quale mondo a quale battito, la macchina da presa, la mano del pittore, i passaggi |
| `mondi.glsl.js` | I diciannove mondi: forme, luci e colori |
| `pittura.glsl.js` | Le pennellate, i contorni, il rilievo del colore e la tela |
| `motore.js` | Tiene insieme il tutto |
| `firma.js` | La firma scritta a mano |
| `battiti.js` | I battiti della canzone |
| `esporta.mjs` | Esporta i fotogrammi per il video (richiede Playwright) |

Per spostare un cambio di scena modifica `da` (numero di battito) in `regia.js`; per cambiare i colori di un mondo modifica la sua funzione `mat` in `mondi.glsl.js`.
