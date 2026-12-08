# LA SOGLIA DEL VENTO — Report di produzione (v6)

Cortometraggio di 120 s, 2880 frame a 24 fps, 1920×816 (2,35:1). La storia è «Il duello», senza voce: musica, effetti e due cartelli.
Lo stile è la mano di Botticelli (china seppia, tempera, oro, il vento di Zefiro) sulla grammatica dell'animazione d'azione giapponese.

## Consegne
| File | Contenuto |
|---|---|
| `../La_Soglia_del_Vento_FINAL.mp4` | Master a piena qualità. **Non nel repository** (supera i 100 MB di GitHub): si rigenera con `--master`. |
| `La_Soglia_del_Vento_web.mp4` | Copia per il repository, con lo stesso audio e gli stessi sottotitoli. |
| `La_Soglia_del_Vento.blend` | Scena completa: set, 3 attori con rig, 11 setup di camera + 40 camere dei tagli, luce-chiave sulla camera. |
| `config/production.json` | Unica fonte di verità: storia, blocking, montaggio (`edit`), segni d'inchiostro (`ink_fx`). `validate_config.py` → "CONFIG VALIDO". |
| `SCENEGGIATURA.md` | Battute, cartelli, atti. |

## Cosa è cambiato dalla v1
| Versione | Lavoro |
|---|---|
| v2 | Storia «Il duello» al posto della voce narrante; tempo fermo (carte, cappello, mare, giostra sospesi); cartelli. |
| v3 | Motion capture reale (camminata e corsa CMU via DeepMimic) sui rig MPFB, mescolato per velocità; piedi piantati con IK; idle a rumore coerente; svolte senza piroette. |
| v4 | Volto vivo (ammiccamenti naturali e legati alle saccadi, palpebre che seguono lo sguardo, bocca che respira); andatura diversa per personaggio; falde del cappotto con inerzia. |
| v5 | Il salto verso l'animazione d'azione, descritto sotto. |
| v6 | Personaggi ridisegnati da anime e braccia più vive, descritto sotto. |

## v5 — recitazione, montaggio e segni da anime
- **Volti.** Sono caricate tutte le 34 unità d'espressione FACS di MPFB e gli occhi sono più grandi. Una libreria di 17 espressioni (paura, terrore, sorpresa, rabbia, sfida, minaccia, ghigno, sforzo, soffio, fierezza, pena, sollievo, dolcezza…) è composta dalle unità e spinta oltre il 100% (×1,45). Ogni personaggio ha la sua linea temporale. I cambi d'espressione durano 3-20 frame e hanno un piccolo rimbalzo (ease-out-back). Le espressioni a bocca aperta abbassano anche la mandibola.
- **Colpi.** Sui momenti chiave c'è uno scatto in 2-3 frame con rimbalzo smorzato, cioè l'impulso di una molla: il portale, il sussulto, la raffica, il cappello strappato, il tempo che riparte, il trombettiere che si piega. La donna alza e chiude l'orologio di scatto.
- **Montaggio.** Il film passa da 11 a 71 tagli, con una durata media di 1,7 s. Gli 11 movimenti di camera originali restano e si alternano a sei «ricette» calcolate sulle pose registrate frame per frame: primissimo piano sugli occhi, primo piano, ripresa dal basso, carrello laterale, controcampo di spalle e inserto sulla mano. Il tutto è completato da zoom improvvisi, spinte in avanti e camera a mano. Sugli impatti la camera dà uno scossone: rumore a 7-9 Hz che decade, con un primo colpo secco verso il basso.
- **Segni d'inchiostro** (`lib/ink_fx.py`). Sono effetti 2D agganciati alla camera tramite `cache/fx_track.json`:
  - il **vento di Zefiro**: nastri di china e crema che escono dalla campana della tromba e finiscono in volute. Restano sospesi per tutto il tempo fermo e ripartono con il tempo;
  - **linee di velocità**: parallele al moto, oppure radiali quando la corsa va verso la camera;
  - **linee di concentrazione** sui volti;
  - **frame d'impatto** in bicromia china/carta, con il primo frame invertito: portale, squillo, cappello, tempo fermo, ripartenza.

  Tutti i tratti cambiano disegno ogni 2 frame, come i disegni a mano.
- **China più decisa** (×1,3), con lo spessore calibrato per ogni taglio.
- **Luce-chiave da anime.** Un sole segue la camera attiva, arriva dall'alto a sinistra e illumina solo gli attori (light linking): i volti si leggono anche sotto i portici senza appiattire il set.

## v6 — personaggi da anime, non manichini
- **Volti ridisegnati.** Sui modelli MPFB si sommano i target di un volto da anime: occhi più alti e grandi (più grandi per la donna, meno per il trombettiere anziano), naso piccolo e stretto, bocca più piccola, mento a punta, zigomi meno marcati, fronte più alta, gambe più lunghe. Sono stati tolti i target da ritratto realistico (labbra e nasi scolpiti).
- **Capelli a ciocche.** Ciocche a lama con la punta aguzza, posate su un ellissoide che approssima la testa: frangia sotto il cappello e nuca per l'uomo, frangia e ciocche lungo il viso per la donna, basette e nuca per il trombettiere. Ogni ciocca è legata all'osso della testa.
- **Linee del corpo più pulite.** La china segna solo gli spigoli netti (sopra i 70°), non ogni piega della mesh.
- **Pelle piatta.** Il sole è diviso in due: uno illumina il set con tutte le ombre, comprese quelle degli attori a terra; l'altro, nella stessa direzione, illumina solo gli attori e prende ombra solo dal set. Così sui corpi non c'è più l'auto-ombra che con 3 campioni diventava grana sulla pelle, e il cel-shading resta netto.
- **Braccia e busto.** Le braccia oscillano di più anche a passo lento. Da fermi non pendono più dritte: si muovono con due rumori lenti sovrapposti. Il busto e l'inclinazione sono più marcati per ogni personaggio.

## Pipeline
1. `00_probe_env.py`: sonda dell'ambiente.
2. `01_build_world_and_set.py`: corridoio, piazza con rosa dei venti, balaustra, mare, giostra, vento, luci, line art.
3. `02_actors_and_cameras.py`: attori MPFB2, motion capture, recitazione, volti, piedi, falde, camere e montaggio, luce-chiave.
4. `03_audio_and_voiceover.py`: musica ed effetti del duello, cartelli.
5. `tools/export_fx_track.py`: traccia della camera e dei punti da seguire per i segni d'inchiostro.
6. `04_render_and_master.py`: passate di render riprendibili, segni d'inchiostro, master FFmpeg, verifica, copia web.
7. `tools/preview_workbench.py`: anteprima veloce del film intero (Workbench, ~1,3 s a frame al 50%) con segni, cartelli e musica.

## Render
- EEVEE (Blender 5.3 come modulo Python) su CPU con llvmpipe, senza GPU: in media 9,3 s a frame a 1920×816 con 3 campioni. Il render v6 è durato circa 6 h 45 min. I 275 frame della clip di prova sono stati riusati, e la ripresa dopo un riavvio del container è ripartita dall'ultimo frame salvato.
- **On ones**: tutti i 2880 frame sono disegnati, in quattro passate da 720 frame.

## Verifica del master (v6)
| Voce | Valore |
|---|---|
| Video | H.264, 1920×816, 24 fps, 2880 frame, 120,000 s |
| Audio | AAC, −13,8 LUFS integrati, picco vero −1,0 dBFS |
| Sottotitoli | mov_text, 5 cartelli |
| Segni d'inchiostro | 1011 frame su 2880 |
| File | master 170,5 MB (fuori dal repository), copia web 93,6 MB |

## Ripieghi rispetto al prompt originale
| Previsto | Usato | Motivo |
|---|---|---|
| Modelli AI opzionali | Disattivati | Hugging Face bloccato |
| Render GPU | EEVEE su CPU | Nessuna GPU |
| Simulazione cloth | Wave sulle falde + pendolo d'inerzia (Hook) | Costo e stabilità su CPU |
| Ombre da tutte le luci | Ombre solo da sole e lampadina | Costo su llvmpipe |
| Effetti 2D in Blender (Grease Pencil) | Passaggio numpy/Pillow sui frame, agganciato alla camera | Controllo e costo per frame (~0,05 s) |

## Difetti residui noti
- I segni d'inchiostro sono disegnati sopra l'immagine: un nastro di vento può passare davanti a un volto anche quando nello spazio sarebbe dietro.
- Le espressioni MPFB spinte al 145% restano meno estreme di un disegno a mano: niente deformazioni «a gomma» della testa.
- Nell'Atto VII (zenit) gli attori sono piccoli nel quadro.
- Sotto gli occhi resta una mezzaluna nera spessa (l'orbita che il bulbo non riempie del tutto dopo il ridisegno anime); si nota soprattutto sul trombettiere.

## Rigenerare
```
EGL_PLATFORM=surfaceless .venv/bin/python 02_actors_and_cameras.py        # scena
EGL_PLATFORM=surfaceless .venv/bin/python tools/export_fx_track.py        # traccia per i segni
EGL_PLATFORM=surfaceless .venv/bin/python tools/preview_workbench.py --pct 50   # anteprima veloce
EGL_PLATFORM=surfaceless .venv/bin/python 04_render_and_master.py --pass A,B,1  # riprendibile
EGL_PLATFORM=surfaceless .venv/bin/python 04_render_and_master.py --master      # segni + master + verifica + copia web
```
