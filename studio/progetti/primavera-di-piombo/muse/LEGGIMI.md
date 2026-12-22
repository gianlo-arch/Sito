# Primavera di piombo — versione Muse

- `prompt.json`: i prompt usati con Muse Image 2.0 (fotogrammi fermi) e Muse Video 2.0 (riprese), con gli id dei riferimenti.
- `monta_muse.py cartella_clip musica_senza_voci.mp3 uscita.mp4`: montaggio, titoli, sottotitoli incisi, colore, missaggio.
- Clip: S1…S9 (prima ripresa), D pistole estratte, O stallo dall'alto, G fucile;
  I1 ingresso di Flora, M1 Mercurio abbassa gli occhiali, E1…E4 occhi del triello, F1…F3 dita sul grilletto,
  P1 petali, C2 caffè, X1 uscita, B1 «Il compare», Z1 finale con gli occhiali.
- Musica: va usata la colonna sonora **senza voci** (separata con demucs). La vecchia traccia conteneva le voci
  del film precedente, che si sentivano sotto quelle nuove.
- Voci: il primo passaggio scrive `presa.mp3` nella cartella delle clip. Dividerla in voci e rumori e salvarle accanto
  come `presa_vo.mp3` e `presa_nv.mp3`: al passaggio dopo le voci si aprono solo dentro le battute del copione.
  Se cambiano i tempi del montaggio, la separazione va rifatta.
- Le battute sono agganciate ai tempi del copione; quando due battute si accavallerebbero vince la recitazione.
