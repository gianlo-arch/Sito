# LE CONDOGLIANZE — production report

> Figures under *Delivery check* were measured on the exported files.

## Third cut
The film was re-edited with a new second half (`recut3.py`, `staging3.py`, `screenplay.LINES3`). All 24 lines of the screenplay remain; twelve short ones were added.
- **Story.** The widow hires an actress to flush out her husband's lover. Nobody at the funeral suffers, except a man. At the wall she tells him what the scene cost; then she gives him her place beside the coffin, and the queue of mourners forms in front of him out of habit.
- **Fourteen new set-ups** (N1–N14, plus F7–F9 for the photograph). N14 is the cortege seen from the ground; N1, the same moment as a wide frieze, was replaced by it and is not in the cut.
- **Score** (`score3.py`, `orchestra.py`): one theme and its variations, played by a sampler on recorded instruments (see credits). It replaces the FluidSynth score in this cut.
- **Voices** (`voices3.py`): the added lines and Alberto's laugh were performed in a third session.

`final/` holds this cut; the first one is in the repository history. The sections below describe the common method.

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
| Score | own composition, written as code; a sampler in NumPy playing recorded instruments (VSCO 2 CE, VCSL), in the third cut |
| Foley, air, rooms | synthesised in NumPy/SciPy |
| Edit, encode, validation | FFmpeg / ffprobe |
| Title type | GFS Didot, Old Standard |

## Method
1. **Exposure.** Every shot is a staged 3D scene (`staging.py`): sets, car, actors with a face rig, clothes, props, sun and camera.
2. **Drawing.** Each exposure is repainted with several thousand strokes, from large to small, that follow the forms (`painting.py`). Flesh is fused like enamel, architecture stays dry and textured. References: Casorati, Donghi, de Chirico.
3. **Movement.** People move *on twos*: one pose every two frames, with holds. Lidia's run and her faint are on ones, with a real 180° shutter. No optical interpolation anywhere.
4. **Print.** Grain, gate weave, slight softness and edge aberration run at 24 (`editing.py`).
5. **Sound.** Rooms and perspective change with the camera; the score stops dead on "Vittorio!"; the wall is played almost dry; the band is heard far away under the last scene, stops for the last line and comes back on the black.

## Settings
- Exposure 44 % of 4096 × 1716 (57 % for wide and close shots), 4 samples per pixel × shot factor, denoised, then painted at 2048 × 858.
- Three Cycles processes with two threads each, 4-core Xeon at 2.3 GHz, 16 GB RAM, no GPU.
- Resumable: every finished exposure is a file; `main.py render` only does what is missing.

## Posters and editable scenes
- Four posters in `previews/locandina_*.png` (2100 × 3000): the cortege from the ground, whose title takes every head but one; the death notice that is also an invoice; the widow's sunglasses; the cut photograph. `final/LE_CONDOGLIANZE_POSTER.png` is the first one until another is chosen (`python poster.py choose NAME`).
- `main.py blend SHOT…` writes Blender scenes with every texture packed (reduced to 2048 pixels). They hold sets, actors, clothes, light and camera, animated only around the exported frame; the full animation is computed by the code. S03, S12A and S19B were exported; at 111–275 MB each they are not in the repository.

## Known limitations
- The drawings are exposed below delivery size and brought to 2048 × 858 by the painting, not by an upscaler.
- The voices are synthetic. They were checked with speech recognition and level meters; nobody involved in the build could listen to them, so they deserve a human ear. Two words of the third cut are the least certain: the whispered "Niente." and one of the four "Condoglianze" in the queue.
- Pacing was reviewed on still frames, strips and measurements, not by watching playback.
- Faces are stylised on purpose; lip movement follows phoneme timing, not a captured performance.
- The car is inspired by a period Italian saloon and carries no maker's badge. Cemetery and people are invented.

## Expenses
| Item | Cost |
|---|---|
| Dialogue: Seed Audio 1.5 through the author's Higgsfield account, at their request, first session (one voice at a time) | 5.88 credits |
| Second session: the car, the wall and Lidia's crying played as scenes, with the first session as voice reference | 8.10 credits |
| Third session: the added lines, the condolences and a laugh that breaks | 5.24 credits |
| Other paid generation services | 0 |
| GPU rental | 0 (considered, not needed) |
| Assets, fonts, voices | 0 |

## Credits required by licences
"Infinite, 3D Head Scan" by Lee Perry-Smith, licensed under a Creative Commons Attribution 3.0 Unported License. Based on a work at www.triplegangers.com.

Instrument recordings of the third cut: *VSCO 2: Community Edition* and *Versilian Community Sample Library*, both by Versilian Studios, released under CC0 1.0. No credit is required; it is given with thanks.

## Delivery check
Measured with `quality_control.py` on the exported files. The picture and subtitle checks were run separately from the container and loudness checks, to stay within a time limit.

| Check | Result |
|---|---|
| Master | ProRes, 2048 × 858 (2.387:1), 24 fps, 2880 frames, 120.000 s, Rec.709, 24-bit 48 kHz stereo |
| H.264 | 2048 × 858, 24 fps, 2880 frames, 120.000 s, Rec.709, AAC 48 kHz stereo, two subtitle tracks |
| Loudness | -16.05 LUFS integrated, -1.58 dBTP true peak |
| Picture | 2880 frames decoded, no unintended black, every cut where the cutting list says, no repeated frames |
| Subtitles | 36 lines in Italian, 36 in English |

`final/LE_CONDOGLIANZE_WEB.mp4` is the viewing copy (93 MB, two-pass from the master). The master and the full-quality MP4 are larger than GitHub accepts and are not in the repository; `deliver.py` rebuilds them.
