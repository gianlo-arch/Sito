# «Il duello del vento» VFX: istruzioni di render per un agente esterno

Il codice è già scritto e verificato su fotogrammi di prova.
**Non va modificato.** All'agente basta preparare la macchina, renderizzare e consegnare il video.

## Requisiti della macchina

- Linux x86_64 (provato su Ubuntu 24.04). Debian o Ubuntu va bene; su altre distro adatta solo la riga `apt-get` di `setup.sh`.
- Almeno 16 GB di RAM (il render usa circa 4–10 GB) e circa 15 GB di disco libero.
- Accesso internet a:
  - `github.com` (questo repo e l'add-on MPFB2);
  - `pypi.org` / `files.pythonhosted.org` (Blender 5.3 come modulo `bpy` e le librerie Python);
  - `astral.sh` (installa `uv`, solo se manca);
  - i mirror `apt` della distro.
- Non serve una GPU: EEVEE gira anche sulla CPU con Mesa.

## Comandi (tutto qui)

```bash
git clone -b claude/magical-darwin-e1h1aw https://github.com/gianlo-arch/Sito.git
cd Sito/duello_vfx
bash setup.sh        # circa 5–10 min: ffmpeg, uv, Blender 5.3 (bpy), MPFB2, librerie Python, verifica finale
bash run_all.sh      # scena → 6 fotogrammi di controllo → render 2058 fotogrammi → audio → montaggio finale
```

Se il repo è privato, il proprietario deve dare all'agente accesso in lettura, oppure passargli una copia della cartella `Sito/`.

## Cosa consegnare

| File | Cos'è |
|---|---|
| `duello_vfx/Il_duello_del_vento_VFX.mp4` | **il corto**: 90 s, 1920×1080, 24 fps, H.264 + AAC |
| `duello_vfx/logs/verifica.txt` | controllo automatico: numero di fotogrammi, durata, loudness |
| `duello_vfx/qa/foglio_qa.png` | foglio con 6 fotogrammi di controllo (utile per capire subito se qualcosa non va) |

## Tempi

- Sulla CPU a 4 core usata qui servono circa 11–16 s a fotogramma, cioè **circa 7–8 ore** in tutto. Con più core si va più veloci.
- Qualità più alta: `PCT=100 SPP=8 bash run_all.sh`. Ci mette circa 3–4 volte di più.
- Solo controllo rapido: `STOP_AFTER_QA=1 bash run_all.sh`. Fa i 6 fotogrammi e il foglio `qa/foglio_qa.png`, poi si ferma.

## Se qualcosa si interrompe

- **Basta rilanciare `bash run_all.sh`.** I fotogrammi già pronti in `render/` vengono saltati e il lavoro riprende da dove si era fermato.
- Il render va a blocchi di 36 fotogrammi, ognuno in un processo nuovo. Un watchdog uccide e riprova un blocco che supera circa 12 GB di RAM (Line Art accumula memoria).
  - Se la macchina ha poca RAM: `CHUNK=12 MAXRSS_KB=7000000 bash run_all.sh`.
- Errori `EGL_BAD_MATCH` nel log sono innocui.
  - Se Blender non parte per EGL su una macchina con GPU, prova `EGL_PLATFORM=surfaceless`, poi `EGL_PLATFORM=device`.
- Il log del render è in `logs/render.log`.

## Testo da incollare all'agente

> Clona `https://github.com/gianlo-arch/Sito.git` sul ramo `claude/magical-darwin-e1h1aw`, entra in `Sito/duello_vfx` ed esegui `bash setup.sh` e poi `bash run_all.sh`.
> Non modificare nessuno script e non riscrivere la scena: devi solo eseguire.
> Se un comando si interrompe, rilancia `bash run_all.sh` (riprende da solo).
> Alla fine consegnami `Il_duello_del_vento_VFX.mp4`, `logs/verifica.txt` e `qa/foglio_qa.png`.
> Se qualcosa fallisce in modo ripetuto, mandami le ultime 50 righe di `logs/render.log` invece di tentare correzioni.

## Cosa contiene il pacchetto (per curiosità)

- `cast.py`: i due pistoleri, fatti con l'add-on MPFB2 (MakeHuman per Blender): corpi, rig, costumi, cappelli, cinturone, revolver ed espressioni.
- `set_desert.py`: il deserto con mesas, sole basso, saguari, sassi, rotolacampo e vento.
- `build_scene.py`: 11 inquadrature con camere a obiettivi diversi; recitazione procedurale (mano che sfiora la fondina, estrazione, sparo, caduta); sudore, polvere, fumo e cappello che vola; shader toon e Line Art.
- `timeline.py`: i tempi del corto da 90 s (inquadrature, tagli del montaggio, sparo), condivisi da scena, post e musica.
- `post.py`: look manga in bianco e nero (retino a 45°, linee d'inchiostro e di velocità, nessuna scritta), grana di pellicola, letterbox e montaggio con ffmpeg.
- `audio.py`: partitura in crescendo (chitarra, archi, coro, ottoni, timpani, fischio, campana) che si spezza prima dello sparo, più vento ed effetti. Tutto è sintetizzato e passato negli effetti `pedalboard`, normalizzato a −14 LUFS.
- `fonts/`: Inter (OFL) e Bitstream Charter, con le licenze.
