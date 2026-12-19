# Vortice Studio

Studio di generazione video AI self-hosted, ispirato alle piattaforme tipo Higgsfield ma
costruito **solo con componenti open source**: i modelli video **Wan 2.1 / 2.2**
(Alibaba, licenza Apache 2.0) eseguiti con Hugging Face Diffusers. Nessuna API a pagamento,
nessun servizio esterno: gira sulla tua GPU.

## Funzioni

- **Testo → Video** e **Immagine → Video**
- **16 movimenti di camera** (dolly, orbita, gru, FPV, crash zoom, bullet time…)
- **10 stili** (cinematico, anime, noir, VHS, claymation…)
- Formati 16:9, 9:16, 1:1, 4:3 · durata 1–7,5 s
- 6 modelli Wan selezionabili (da 1.3B per GPU consumer a 2.2 A14B MoE)
- **LoRA effetti**: carica qualsiasi LoRA Wan da Hugging Face o da disco
- Coda dei job con avanzamento in tempo reale, libreria, download, riuso dei parametri, seed
- **Regia**: carica un film o un montaggio, Vortice trova i tagli e prende il fotogramma d'inizio di ogni shot (cancellando le didascalie); ogni shot si rigira con Wan 2.2 A14B Image→Video e il film si rimonta a 24 fps (interpolazione di movimento) con colonna sonora e didascalie, senza deriva audio
- **Wan 2.2 Lightning**: LoRA a 4–8 passi sui due esperti del modello MoE, circa 1 minuto a clip 1280×544 su H200
- **Qwen-Image / Qwen-Image-Edit** per fotogrammi chiave e ritratti di riferimento
- Formato cinema 2,35:1 (1280×544)
- **Modalità demo** senza GPU (clip segnaposto) per provare l'interfaccia

## Avvio rapido

```bash
cd studio/backend
pip install -r requirements.txt
python app.py            # http://localhost:7860
```

Senza GPU CUDA parte automaticamente in modalità demo (forzabile con `VORTICE_MOCK=1`).

Con Docker (GPU NVIDIA):

```bash
docker build -t vortice studio/
docker run --gpus all -p 7860:7860 -v $PWD/data:/data -v $PWD/models:/models vortice
```

I pesi vengono scaricati da Hugging Face al primo uso di ciascun modello.

## Requisiti GPU indicativi

| Modello | VRAM | Note |
|---|---|---|
| Wan 2.1 T2V 1.3B | ~8–12 GB | consigliato per iniziare, 480p |
| Wan 2.2 TI2V 5B | ~24 GB | testo+immagine, 720p, 24 fps |
| Wan 2.1 14B / I2V 480p | 40+ GB | oppure `VORTICE_OFFLOAD=1` |
| Wan 2.2 A14B (T2V/I2V) | 80 GB | oppure `VORTICE_OFFLOAD=1` (lento) |

`VORTICE_OFFLOAD=1` attiva l'offload su CPU: usa meno VRAM al costo della velocità.

## Variabili d'ambiente

| Variabile | Default | Significato |
|---|---|---|
| `VORTICE_MOCK` | auto | `1` = modalità demo |
| `VORTICE_OFFLOAD` | `0` | `1` = CPU offload del modello |
| `VORTICE_OUTPUTS` | `studio/outputs` | cartella video e upload |
| `VORTICE_WAN22_I2V_PATH` | Hugging Face | Wan 2.2 I2V A14B (Diffusers) |
| `VORTICE_W22_LIGHTNING` | — | cartella della LoRA Wan2.2-Lightning I2V (`high_noise_model` / `low_noise_model`) |
| `PORT` / `HOST` | `7860` / `0.0.0.0` | indirizzo del server |

## API

- `GET /api/catalog` — modelli, camere, stili, formati
- `POST /api/upload` — carica immagine (multipart `file`)
- `POST /api/generate` — `{prompt, model, camera, style, aspect, seconds, steps, guidance, seed, negative, image, lora, lora_scale}`
- `GET /api/jobs`, `GET /api/jobs/{id}`, `DELETE /api/jobs/{id}`
- `POST /api/shots` — `{video, threshold, max_dur, width, height, erase:[{start,end,box:[x,y,w,h]}]}` → shot con fotogramma d'inizio
- `POST /api/montage` — `{segments:[{job|upload, start, dur, interp}], audio, captions:[{text,start,end,x,y,size}], width, height, fps}` · `GET /api/montage/{id}`

## Struttura

```
studio/
  backend/app.py       server FastAPI
  backend/engine.py    coda job + pipeline Wan (Diffusers) + modalità demo
  backend/presets.py   modelli, movimenti di camera, stili, risoluzioni
  frontend/            interfaccia web (HTML/CSS/JS, nessun build)
```

Nota: progetto indipendente, non affiliato a Higgsfield. Nome, interfaccia e codice sono originali.
