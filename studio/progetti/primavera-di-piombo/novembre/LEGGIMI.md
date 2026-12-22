# Primavera di piombo — la versione di novembre, corretta

Il montaggio, le inquadrature, l'entrata di Flora, la musica e i tempi sono quelli del primo film di novembre
(119,875 secondi, 2877 fotogrammi). Sono cambiati soltanto gli errori, la resa e le voci.

## Che cosa è stato corretto
- **Resa**: tutto il girato portato da 630 a 1080 righe, meno arancio, neri più profondi, grana fine.
- **Voci**: rifatte da capo tutte le battute, con gli stessi timbri. Le vecchie sono state tolte sottraendo la presa
  diretta di ogni scena, riallineata al campione: sotto le battute nuove resta solo la musica.
- **Triello**: solo occhi, sempre più stretti; le dita sul grilletto arrivano dopo il «Tre».
- **Riprese rifatte** (stessa inquadratura): stallo dall'alto, scarica di petali, «Tre», sorriso di Flora, Sandro che si toglie il grembiule,
  Flora e Sandro al banco, occhi di Sandro, Alfa sul lungarno.
- **Lenti di Mercurio**: tolti il marchio e le righe rosse.
- **Finale**: Flora si mette gli occhiali e sorride, senza voce; «FINE» non le copre più il viso.

## Come si rimonta
Nella cartella di lavoro servono `up/` (86457dbf, 911a7d98, a3820e81 e i rulli A, B, C a 1080p), `src/` (clip originali di novembre),
`vo/` (voci rifatte), `audio/` (tracce separate con demucs) e `79703587.mp4` (film di novembre, per la musica).

    monta_video.py CARTELLA     # immagini -> video.mp4 (rifà solo i pezzi cambiati)
    monta_audio.py CARTELLA     # voci, musica ed effetti -> mix.wav

`pulisci_lenti.py` toglie il marchio e le righe rosse dalle lenti di Mercurio (fotogrammi estratti in `lens/`).
`instagram.py CARTELLA` prepara il Reel verticale con sottotitoli incisi e la copertina; `instagram.txt` è la didascalia.
`prompt.json` contiene le istruzioni usate per immagini, riprese e voci; `sottotitoli.vtt` i sottotitoli con i tempi nuovi.
