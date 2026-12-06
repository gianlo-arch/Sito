# NOTE Agente 3 - Audio e voce narrante

Script: `03_audio_and_voiceover.py` (eseguire con `.venv/bin/python`). Tutti i tempi, testi, cue, ducking,
sezioni e seed (`seeds.music` = 7108) sono letti da `config/production.json`. Tutto sintetizzato
(numpy/scipy), melodie originali in re minore, nessuna citazione di temi esistenti.

## Consegne
- `audio/stem_music.wav`, `audio/stem_sfx.wav`, `audio/stem_vo.wav`, `audio/colonna_sonora.wav`
  (48 kHz, 24 bit, stereo, 5760000 campioni = 120.000 s). Gli stem sono gia' al guadagno del mix e
  `stem_music` e' **gia' con ducking**: music + sfx + vo = colonna_sonora (campione per campione).
- `audio/vo/vo_1..5.wav` (battute trattate, con coda di riverbero), `subs/la_soglia_del_vento.it.srt`,
  `audio/spectrogram.png` (controllo visivo).

## Sezioni (frame f -> (f-1)/24 s)
1. 0:00-0:15 bordone di re minore (celli/contrabbassi, ensemble detunato, swell lento), "respiro" di rumore
   grave; SFX: ticchettio d'orologio secco in stanza piccola (fino alla campana), vento di corridoio
   con raffiche, cigolio della lampadina a pendolo (periodo 3.1 s, smorzamento dal config).
2. 0:15-0:30 campana tubolare (sintesi modale) a 15.000 s; crescendo di archi Dm-Bb-Gm-A con filtro che
   si apre, rulli di timpano (re, poi la) in crescendo; SFX: cigolio portale frame 240-420 (stick-slip
   + risonanze legno), vento marino che si apre in stereo intorno a 0:18.
3. 0:30-0:50 fischio solista (sinusoide + 2a armonica, portamento, vibrato 5.5 Hz ritardato 0.3 s,
   respiro), chitarra baritona twang (Karplus-Strong + saturazione tanh + eco ping-pong 0.45 s),
   timpani sui tagli 861/981/1081; seconda frase del fischio dopo la fine di VO2.
4. 0:50-1:08 ostinato di chitarra baritona in crome a 100 bpm (Dm-Dm-Bb-A-Dm-Dm-Gm-A) con raddoppio
   all'ottava dalla 5a battuta, archi in tremolo che crescono, timpani, rullo verso la campana.
5. 1:08-1:25 campana a 68.000 s, archi caldi, tromba solista (sintesi additiva con brillantezza che si
   apre sull'attacco, vibrato, fiato) da 70.79 s; frase culminante dopo la fine di VO3.
6. 1:25-1:42 arpeggio di chitarra nylon (Karplus-Strong morbido), ripresa sparsa del fischio prima e
   dopo VO4.
7. 1:42-2:00 Gm - Asus4 - A - **Re maggiore add6** (D-F#-A-B) con archi, chitarra e fischio in maggiore;
   onde del mare (rumore filtrato con swell, stereo); campana finale a 112.0 s; tutto a
   silenzio entro 119.8 s (ultimo campione > -90 dBFS: 119.18 s).
Fade-in globale di 1.0 s. Riverbero a convoluzione (IR sintetica di rumore decrescente,
RT60 3.0 s per la musica, 0.35 s per la stanza dell'orologio).

## Voce narrante
Piper `it-riccardo_fasol-x-low` (edge-tts non raggiungibile), una frase alla volta (pausa
0.5 s), length-scale 1.12 (~ -10 %), pitch -60 cent (sox),
16 -> 48 kHz. Catena: passa-alto 80 Hz, +2.0 dB @200 Hz,
+1 dB @380 Hz (corpo), -1.5 dB @2.9 kHz, +1 dB @5.2 kHz, gate morbido (-14 dB) tra le parole,
de-esser dinamico 5.2-7.9 kHz, compressione 2.5:1, riverbero stanza grande ~1.1 s al
8 %, centro stereo. Ducking musica -4.0 dB, attacco
150 ms, rilascio 400 ms (inseguitore d'inviluppo sulla VO, hold 250 ms).

| VO | cue s | inizio s | fine s | durata s | limite s | length-scale | esito |
|---|---|---|---|---|---|---|---|
| VO1 | 4.000 | 4.000 | 10.405 | 6.41 | 34.75 | 1.120 | ok |
| VO2 | 35.000 | 35.000 | 41.895 | 6.89 | 70.75 | 1.120 | ok |
| VO3 | 71.000 | 71.000 | 79.045 | 8.04 | 88.75 | 1.120 | ok |
| VO4 | 89.000 | 89.000 | 94.130 | 5.13 | 113.75 | 1.120 | ok |
| VO5 | 114.000 | 114.000 | 116.510 | 2.51 | 119.00 | 1.120 | ok |

## Misure
- Mix integrato (ffmpeg ebur128): **-17.0 LUFS**, LRA 11.6 LU,
  true peak -1.8 dBFS; picco campione -1.82 dBFS.
- Stem: music -18.1 LUFS, sfx -30.7 LUFS,
  vo -16.7 LUFS.
- Mastering a -14.0 LUFS / -1.0 dBTP
  lasciato all'agente successivo (qui headroom).

| evento | atteso s | rilevato s | delta ms |
|---|---|---|---|
| campana 15.000 | 15.000 | 15.001 | +1.0 |
| campana 68.000 | 68.000 | 68.002 | +2.0 |
| campana finale | 112.000 | 112.001 | +1.0 |
| timpano f861 | 35.833 | 35.838 | +5.0 |
| timpano f981 | 40.833 | 40.837 | +4.0 |
| timpano f1081 | 45.000 | 45.007 | +7.0 |

## Compromessi
- Voce: modello Piper x-low (16 kHz, banda <= 8 kHz): timbro un po' sintetico; migliorato con EQ,
  gate e riverbero ma resta una TTS. Il pitch "-4Hz" e' approssimato con -60 cent.
- Sottotitoli: tempi reali misurati sull'audio; frasi > 84 caratteri divise sulla pausa della virgola,
  righe <= 42 caratteri.
- La campana finale (112.0 s) non e' nel config: scelta di regia di questo agente.
