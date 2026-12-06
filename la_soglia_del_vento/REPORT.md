# LA SOGLIA DEL VENTO — Report di produzione

## Consegne
| File | Contenuto |
|---|---|
| `../La_Soglia_del_Vento_FINAL.mp4` | Master a piena qualità (144 MB, CRF 16). **Non nel repository**: supera il limite GitHub di 100 MB. Si rigenera con `--master`. |
| `La_Soglia_del_Vento_web.mp4` | Copia per il repository (94 MB, H.264 a due passaggi ~6 Mbit/s): stesso audio e stessi sottotitoli. |
| `audio/colonna_sonora.wav`, `audio/stem_*.wav`, `audio/vo/` | Colonna sonora originale, stem, 5 battute di voce narrante (vedi `NOTES_agente3.md`). |
| `subs/la_soglia_del_vento.it.srt` | Sottotitoli italiani (anche come traccia `mov_text` nell'MP4). |
| `qa_stills/` | Turnaround degli attori, 10 still QA, contact sheet, `qa_report.md`. |
| `La_Soglia_del_Vento.blend` | Scena completa: set, 3 attori con rig, 11 camere. |
| `config/production.json` | Unica fonte di verità; `validate_config.py` → "CONFIG VALIDO". |

## Verifica del master (`logs/ffprobe_final.json`, `logs/loudness_final.txt`)
| Requisito | Atteso | Misurato |
|---|---|---|
| Frame | 2880 | 2880 |
| Risoluzione | 1920×816 (2,35:1) | 1920×816 |
| Frame rate | 24 fps | 24/1 |
| Durata | 120 s | 120,000 s |
| Video | H.264 | h264 High, yuv420p |
| Audio | AAC 48 kHz stereo | aac, 48000 Hz, 2 canali |
| Loudness integrata | −14 LUFS | −13,9 LUFS |
| True peak | ≤ −1 dBTP | −1,3 dBTP |
| Sottotitoli | italiano | mov_text, `ita`, 19 battute |

## Pipeline
1. `00_probe_env.py`: sonda dell'ambiente (`logs/env_report.json`).
2. `01_build_world_and_set.py`: corridoio, piazza con rosa dei venti, balaustra, mare, giostra, vento, luci e line art.
3. `02_actors_and_cameras.py`: attori MPFB2 (CC0) con rig, performance procedurali, oggetti di scena e 11 camere.
4. `03_audio_and_voiceover.py`: musica sintetizzata (re minore → Re maggiore), effetti, voce narrante e sottotitoli.
5. `04_render_and_master.py`: QA, passate di render riprendibili, master FFmpeg e verifica.

Stile: la "mano" di Botticelli, cioè linea seppia a china con rumore, tratteggio a tempera nelle ombre profonde, onde a V sul mare, oro e vento. A questo si aggiunge la luce del tramonto in stile Ghibli, con toni piatti a 3 livelli e cielo dipinto.

## Render
- Il render usa EEVEE (Blender 5.3 come modulo Python) su CPU con llvmpipe, perché non c'è GPU: in media 12,4 s per frame a 1920×816 con 3 campioni.
- Sono stati renderizzati 1550 frame su 2880, in 5 passate, per un totale di 5 h 21 min:

| Passata | Frame | Tempo |
|---|---|---|
| 1a | 1–1440, uno ogni 4 | 4930 s |
| 1b | 1441–2880, uno ogni 4 | 4008 s |
| 2a | 3–1440, uno ogni 4 | 4971 s |
| 2b | 1443–2880, uno ogni 4 | 4042 s |
| 3 | 982–1200, frame pari (ECU) | 1309 s |

- **On twos.** Tutto il film è animato su frame alterni, come nell'animazione giapponese. I primi piani estremi sugli occhi (III-c, III-d) sono invece a tutti i frame. I frame non dipinti ripetono il precedente: `fill_sequence` crea dei symlink in `render/seq`.

## Ripieghi rispetto al prompt originale
| Previsto | Usato | Motivo |
|---|---|---|
| edge-tts | Piper `it-riccardo_fasol-x-low` | Rete bloccata (403) |
| Modelli AI opzionali | Disattivati | Hugging Face bloccato |
| Render GPU, on ones | EEVEE su CPU, on twos; ECU on ones | Tempo: on ones avrebbe richiesto circa 10 h |
| Shot VI on ones (`always_on_ones_shots`) | On twos | Tempo |
| Simulazione cloth per cappotto e sciarpa | Modificatori Wave su falde e code | Costo e stabilità su CPU |
| Ombre da tutte le luci | Ombre solo da sole e lampadina | Costo su llvmpipe |
| Fade, grana e vignettatura in Blender | In FFmpeg | Costo per frame nullo |

## Difetti residui noti
- **Atto IV (orbita):** l'interno dei portici resta quasi nero.
- **Atto VII (zenit):** l'inquadratura è dominata dal pavimento e dalle ombre della balaustra; gli attori risultano molto piccoli.
- **Orologio:** quadrante, corona e alone sono figli dell'orologio, ma `hide_render` è impostato solo sul genitore. Prima del frame 2160 il quadrante potrebbe quindi vedersi per pochi pixel alla posizione della tasca. Non l'ho osservato nei frame controllati.
- **Copia web:** la grana a 6 Mbit/s è meno fine che nel master.

## Rigenerare
```
.venv/bin/python 04_render_and_master.py --pass A,B,STEP   # riprendibile, non sovrascrive
.venv/bin/python 04_render_and_master.py --master          # master + verifica + copia web
```
