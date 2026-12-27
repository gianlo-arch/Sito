# Due Pierrot

La storia d'amore di due Pierrot che corrono dentro mondi dipinti, a tempo con «Non farmi ridere» di giansenista. È tutto codice: nessuna immagine esterna, nessun modello 3D, nessun generatore di immagini.

**Loro.** Lui ha la calotta nera, i bottoni neri e le ombre blu. Lei ha il cono bianco, i bottoni rossi e le ombre rosa. Sotto il costume c'è uno scheletro che corre con gli angoli di anche, ginocchia e caviglie di una corsa vera; maniche, casacca e cappello lo seguono in ritardo.

**La pittura.** Ogni mondo è una scena tridimensionale calcolata che nessuno vede mai: serve da modello a un pittore di pennellate curve, che seguono la forma e viaggiano con la materia. Sulle figure il pittore prende un pennello più fine. L'aria è quella di Munch e De Chirico, le composizioni sono originali.

## La storia

Sessantasette scene in cinquantasette mondi, sui 4 minuti e 19 della canzone intera. Ogni cambio di scena cade su un battito, e la storia segue le parole.

| Minuto | Scene | Che cosa succede |
| --- | --- | --- |
| 0:00 | Le tende, la città arrotolata, i profili, l'altalena | Ognuno per conto suo: si apre il sipario, si intravedono |
| 0:16 | Le setole, i limoni, le gocce, i papaveri | Il vestito blu coi limoni è un mare di stoffa; due gocce di rosso, il profumo |
| 0:31 | Il trapezio, la scala, il parasole, la gabbia, i volti | Le mani si sfiorano e non si prendono; la promessa è una ruota in cui lui corre |
| 0:50 | Il pontile, i portici, il nastro, il treno, il bosco, il giro | Si inseguono e si trovano |
| 1:12 | Il pianeta, il gigante, la facciata, l'onda nera | Insieme, contro tutto |
| 1:25 | Gli anelli dell'albero, le candele | Cent'anni, e altri cento |
| 1:31 | Il ponte, la luna-culla, i tavoli, i palloni | Il lungarno, la luna nell'acqua, le rose di tavolo in tavolo |
| 1:47 | Il domino, il labirinto, la folla | Il gioco: lasciarsi passare, raggiungersi, riconoscersi fra cento uguali |
| 1:58 | L'orologio, gli ingranaggi, la clessidra | Fra un minuto |
| 2:08 | I fuochi, i dodici mesi, le risate, la buonanotte | Un anno a decidere; dietro ogni finestra ci sono loro due, e le luci si spengono |
| 2:22 | Le campane, il libro, i capelli, la partitura, i tasti | La corsa dentro la musica |
| 2:42 | Le due finestre, la tavola spaccata, le fotografie, la crosta | Mezzanotte, le colpe divise, le foto restituite |
| 3:01 | Il ponte levatoio, i volti, la statua, l'onda | Ogni risata riabbassa il ponte; poi lui non ride più |
| 3:17 | Il trapezio, la giostra, le risate, il letto, la domenica, i limoni, gli anelli | Questa volta lui la prende; tornano luglio e il cielo blu |
| 3:45 | Lo strappo, la caduta, la lacrima, l'ombra | La terra si apre tra loro |
| 4:00 | I quadri, il volo, la ruota, il bacio | Si ritrovano |

## Guardarlo

La pagina usa moduli JavaScript, quindi va aperta da un server e non con un doppio clic:

```sh
cd due-pierrot && python3 -m http.server 8000
```

Poi apri `http://localhost:8000`. Servono WebGL2 e una buona scheda grafica: sui computer lenti il video esportato è molto più fluido.

La canzone non è nel repository, che è pubblico: metti la canzone intera in questa cartella, con il nome `non-farmi-ridere.m4a`.

## I file

| File | Che cosa fa |
| --- | --- |
| `regia.js` | Quale scena a quale battito, dove corrono, la macchina da presa |
| `pierrot.js` | Lo scheletro: corsa, passo, salto, mani che si tengono, abbraccio |
| `pierrot.glsl.js` | Il costume e i volti |
| `mondi.glsl.js` | I mondi: forme, luci e colori |
| `pittura.glsl.js` | Le pennellate, i contorni, il rilievo del colore e la tela |
| `motore.js` | Tiene insieme il tutto |
| `firma.js` | La firma scritta a mano |
| `battiti.js` | I battiti della canzone |
| `esporta.mjs` | Esporta i fotogrammi per il video (richiede Playwright) |

Per spostare un cambio di scena modifica `a` (il secondo, agganciato al battito più vicino) in `regia.js`; per cambiare i colori di un mondo modifica la sua parte `@MAT` in `mondi.glsl.js`.
