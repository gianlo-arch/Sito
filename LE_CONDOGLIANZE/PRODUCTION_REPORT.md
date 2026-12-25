# LE CONDOGLIANZE — production report

> Figures under *Delivery check* were measured on the exported files.

## What it is
A 120-second Italian black comedy, September 1974. 24 fps, 2880 frames, 2.39:1, 48 kHz stereo, Italian dialogue.
Everything on screen and on the soundtrack is built, performed, lit, painted, played and mixed by code in this folder. **No video generator and no image generator was used.** The only outside service is the speech model that performs the dialogue.

## Tools (all free / open source)
| Job | Tool |
|---|---|
| Geometry, rigs, cloth and hair, light, exposure | Blender 5.3 as a Python module (`bpy`), Cycles on CPU |
| Bodies | MakeHuman / MPFB2 base mesh and morph targets (CC0) |
| Skin micro-detail | derived from *Infinite, 3D Head Scan* (see credits); used for pores and fine relief only, never for a likeness |
| Painting, print, grain, subtitles timing | NumPy, SciPy, Numba, OpenCV, Pillow |
| Voices | Seed Audio 1.5 (through Higgsfield), imported by `voices.py`; Piper + WORLD, run locally, for the guide track and the mouth timing |
| Dialogue check | sherpa-onnx speech recognition, run locally |
| Score | own composition, written as code; FluidSynth with FluidR3 GM, plus synthesis in NumPy |
| Foley, air, rooms | synthesised in NumPy/SciPy |
| Edit, encode, validation | FFmpeg / ffprobe |
| Title type | GFS Didot, Old Standard |

## Method
1. **Exposure.** Every shot is a staged 3D scene (`staging.py`): sets, car, actors with a face rig, clothes, props, sun and camera.
2. **Drawing.** Each exposure is repainted with several thousand strokes, from large to small, that follow the forms (`painting.py`). Flesh is fused like enamel, architecture stays dry and textured. References: Casorati, Donghi, de Chirico.
3. **Movement.** People move *on twos*: one pose every two frames, with holds. Lidia's run and her faint are on ones, with a real 180° shutter. No optical interpolation anywhere.
4. **Print.** Grain, gate weave, slight softness and edge aberration run at 24 (`editing.py`).
5. **Sound.** Rooms and perspective change with the camera; the score stops dead on "Vittorio!" and comes back only on the final black.

## Settings
- Exposure 44 % of 4096 × 1716 (57 % for wide and close shots), 4 samples per pixel × shot factor, denoised, then painted at 2048 × 858.
- Three Cycles processes with two threads each, 4-core Xeon at 2.3 GHz, 16 GB RAM, no GPU.
- Resumable: every finished exposure is a file; `main.py render` only does what is missing.

## Posters and editable scenes
- Three posters in `previews/locandina_*.png` (2100 × 3000): the death notice that is also an invoice, the widow's sunglasses, the cut photograph. `final/LE_CONDOGLIANZE_POSTER.png` is the first one until another is chosen (`python poster.py choose NAME`).
- `main.py blend SHOT…` writes Blender scenes with every texture packed (reduced to 2048 pixels). They hold sets, actors, clothes, light and camera, animated only around the exported frame; the full animation is computed by the code. S03, S12A and S19B were exported; at 111–275 MB each they are not in the repository.

## Known limitations
- The drawings are exposed below delivery size and brought to 2048 × 858 by the painting, not by an upscaler.
- The voices are synthetic. They were checked with speech recognition and level meters; nobody involved in the build could listen to them, so they deserve a human ear.
- Pacing was reviewed on still frames, strips and measurements, not by watching playback.
- In S18, while the photograph is turned over, the glove is a flat black silhouette for about half a second.
- Faces are stylised on purpose; lip movement follows phoneme timing, not a captured performance.
- The car is inspired by a period Italian saloon and carries no maker's badge. Cemetery and people are invented.

## Expenses
| Item | Cost |
|---|---|
| Dialogue: Seed Audio 1.5 through the author's Higgsfield account, at their request, first session (one voice at a time) | 5.88 credits |
| Second session: the car, the wall and Lidia's crying played as scenes, with the first session as voice reference | 8.10 credits |
| Other paid generation services | 0 |
| GPU rental | 0 (considered, not needed) |
| Assets, fonts, voices | 0 |

## Credits required by licences
"Infinite, 3D Head Scan" by Lee Perry-Smith, licensed under a Creative Commons Attribution 3.0 Unported License. Based on a work at www.triplegangers.com.

## Delivery check
Measured with `quality_control.py` on the exported files. The picture and subtitle checks were run separately from the container and loudness checks, to stay within a time limit.

| Check | Result |
|---|---|
| Master | ProRes, 2048 × 858 (2.387:1), 24 fps, 2880 frames, 120.000 s, Rec.709, 24-bit 48 kHz stereo |
| H.264 | 2048 × 858, 24 fps, 2880 frames, 120.000 s, Rec.709, AAC 48 kHz stereo, two subtitle tracks |
| Loudness | -16.04 LUFS integrated, -1.54 dBTP true peak |
| Picture | 2880 frames decoded, no unintended black, every cut where the cutting list says, no repeated frames |
| Subtitles | 24 lines in Italian, 24 in English |

`final/LE_CONDOGLIANZE_WEB.mp4` is the viewing copy (97 MB, two-pass from the master). The master and the full-quality MP4 are larger than GitHub accepts and are not in the repository; `main.py` rebuilds them.
