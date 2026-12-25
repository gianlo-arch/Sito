"""Cycles exposure of the set-ups: resumable, one EXR per frame, CPU or OptiX.

    python rendering.py S03 --frames 216,250 --pct 40 --spp 12 --out previews/stills --develop
    python rendering.py S03                    # every missing frame of the shot at master size
"""
import argparse, json, sys, time, os, warnings; warnings.filterwarnings("ignore")
import numpy as np, bpy
from pathlib import Path
from config import *
from timeline import SHOTS, BY_ID

SPP = 24
STILL = {"S04": lambda t: True}                                            # "nessun movimento": nothing on screen moves, one drawing every eight frames is the shot
def settings(pct=100, spp=SPP, threads=0, gpu=False, blur=True, w=MASTER_W, h=MASTER_H):
    S = bpy.context.scene; R, C = S.render, S.cycles; R.engine = "CYCLES"; R.fps = FPS; R.resolution_x, R.resolution_y, R.resolution_percentage = w, h, pct; C.samples = spp; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.denoising_input_passes = "RGB_ALBEDO_NORMAL"; C.denoising_prefilter = "FAST"
    C.max_bounces = 4; C.diffuse_bounces = 2; C.glossy_bounces = 4; C.transmission_bounces = 4; C.transparent_max_bounces = 12; C.caustics_reflective = C.caustics_refractive = False; C.sample_clamp_indirect = 6.; C.blur_glossy = .5; C.use_light_tree = True; S.cycles_curves.shape = "RIBBONS"; C.use_fast_gi = False
    R.use_motion_blur = blur; R.motion_blur_shutter = SHUTTER; R.motion_blur_position = "CENTER"; R.use_persistent_data = True; R.film_transparent = False; I = R.image_settings; I.media_type = "MULTI_LAYER_IMAGE"; I.file_format = "OPEN_EXR_MULTILAYER"; I.color_depth = "16"; I.exr_codec = "ZIP"; V = bpy.context.view_layer; V.use_pass_normal = V.use_pass_object_index = V.use_pass_z = True; S.view_settings.view_transform = "Raw"; R.use_overwrite = True
    if threads: R.threads_mode = "FIXED"; R.threads = threads
    if gpu:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; C.device = "GPU"; C.denoiser = "OPTIX" if gpu == "optixdn" else "OPENIMAGEDENOISE"; C.denoising_use_gpu = True
    return S

def stage(sid, only=None):
    """Empty Blender, build the set-up, bake performances and camera, collect screen tracks for the lab."""
    import staging; bpy.ops.wm.read_factory_settings(use_empty=True); import body_animation as ba; st = staging.St(sid, only); t = time.time(); ba.STEP[0] = staging.ONES.get(sid, lambda t: 2); staging.REG[sid](st);
    for o in bpy.data.objects:                                                    # mattes for the painter: 2 = bare skin, 1 = everything else that belongs to a person
        if o.parent and o.parent.type == "ARMATURE" and o.type in ("MESH", "CURVES"): o.pass_index = 2 if o.name.endswith(".body") else 1
    st.cam.bake(st.fr); S = bpy.context.scene; S.frame_start, S.frame_end = st.sh.start, st.sh.end - 1; st.build_s = time.time() - t
    S.frame_set(st.fr[len(st.fr) // 2]); cam_R = [list(r) for r in st.cam.ob.matrix_world.to_3x3()]
    meta = dict(cam=cam_R, seed=int(sum(map(ord, sid))), id=sid, static=bool(getattr(st, "static", False)), look=st.look, smoke=getattr(st, "smoke", None), spp=st.spp, track={})
    if st.track:
        from bpy_extras.object_utils import world_to_camera_view as wv; from mathutils import Vector; S.render.resolution_x, S.render.resolution_y = MASTER_W, MASTER_H
        hid = [o for o in bpy.data.objects if o.type != "CAMERA" and not o.hide_viewport]                       # only the camera has to move for this
        for o in hid: o.hide_viewport = True
        for k, f in st.track.items():
            L = []
            for fr in range(st.sh.start, st.sh.end):
                if fr not in st.fr: L.append(L[-1] if L else [.5, .5]); continue
                S.frame_set(fr); q = wv(S, st.cam.ob, Vector(f(fr / FPS))); L.append([round(q.x, 4), round(1 - q.y, 4)])
            meta["track"][k] = L
        for o in hid: o.hide_viewport = False
    SCENES.mkdir(exist_ok=True); tmp = SCENES / f"{sid}.{os.getpid()}.tmp"; tmp.write_text(json.dumps(meta)); tmp.replace(SCENES / f"{sid}.json"); st.meta = meta; return st

def smoke_for(meta, frame, shape, start):
    from compositing import smoke_layer; sm = meta.get("smoke"); 
    if not sm: return None
    t = frame / FPS; src = []; i = min(max(frame - start, 0), len(next(iter(meta["track"].values()))) - 1)
    if "ember" in sm and sm["ember"][0] <= t <= sm["ember"][1]: src.append(("ember", meta["track"]["ember"][i], .34 * sm.get("gain", .5) * min(1, (t - sm["ember"][0]) / .5)))
    if "breath" in sm and t >= sm["breath"][0]: a = t - sm["breath"][0]; d = 1 if meta["track"]["ember"][0][0] >= meta["track"]["mouth"][0][0] else -1; src.append(("breath", meta["track"]["mouth"][min(int((sm["breath"][0]) * FPS) - start, i)], (.36 * min(1, a / .25) * np.exp(-a / 1.1), 0, a, d)))
    return smoke_layer(shape, frame, src) if src else None

def schedule(sid, pas=-1):
    """Drawings of a shot, coarse to fine: after a quarter of the work the whole shot can already be watched."""
    import staging, body_animation as ba; sh = BY_ID[sid]; ba.STEP[0] = staging.ONES.get(sid, lambda t: 2); D = sorted({max(ba.beat(f), sh.start) for f in range(sh.start, sh.end)});
    still = STILL.get(sid); D = [f for i, f in enumerate(D) if not (still and i % 4 and still(f / FPS))]
    if still: return (D if pas < 1 else [])
    return (D[0::4] if pas < 1 else []) + (D[2::4] + D[1::4] + D[3::4] if pas != 0 else [])

def expose(st, frames, out, develop=False, bits=8):
    import body_animation as ba
    S = bpy.context.scene; out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for f in frames:
        if ba.beat(f) != f and not develop: continue                                  # the drawing of the frame before is still up
        p = out / f"{f:05d}.exr"
        if p.exists() and p.stat().st_size > 2000 and not develop: continue
        t = time.time(); S.frame_set(f); tmp = out / f"tmp_{f:05d}.exr"; S.render.filepath = str(tmp); bpy.ops.render.render(write_still=True); tmp.rename(p); print(f"{st.id} {f} {time.time() - t:.1f}s", flush=True)
        if develop: import compositing as cp; ly = cp.read_layers(p, st.meta["cam"]); im = ly["rgb"]; h, w = im.shape[:2]; k = 1 if w >= 1000 else 2; cp.write_png(p.with_suffix(".png"), cp.develop(im, f, smoke=smoke_for(st.meta, f, (h * k, w * k), st.sh.start), layers=ly, size=(w * k, h * k), seed=st.meta["seed"], boil=ba.beat(f), **st.look))

def portable(p, side=2048):
    """Saves the open scene with every picture inside the file, so that it opens complete on any computer."""
    for im in [i for i in bpy.data.images if i.source == "FILE"]:
        if max(im.size) > side: k = side / max(im.size); im.scale(max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k)))
        im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(p).resolve()), compress=True)
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("shot"); a.add_argument("--frames"); a.add_argument("--pct", type=int, default=100); a.add_argument("--spp", type=int, default=SPP); a.add_argument("--threads", type=int, default=0); a.add_argument("--out"); a.add_argument("--develop", action="store_true"); a.add_argument("--gpu", action="store_true"); a.add_argument("--noblur", action="store_true"); a.add_argument("--blend"); a.add_argument("--part", default="0/1"); a.add_argument("--full", action="store_true", help="bake the whole shot even when only some frames are exposed"); a.add_argument("--pass", dest="pas", type=int, default=-1, help="0 = every fourth drawing, 1 = the others"); q = a.parse_args(); sh = BY_ID[q.shot]
    st = stage(q.shot, [int(x) for x in q.frames.split(",")] if q.frames and not q.full else None); print(q.shot, "built", round(st.build_s, 1), "s", flush=True); S = settings(q.pct, max(3, round(q.spp * st.spp)), q.threads, q.gpu, not q.noblur and q.shot in __import__("staging").ONES)            # a pose that is held cannot blur
    if q.blend: portable(q.blend)
    i, n = map(int, q.part.split("/")); fr = [int(x) for x in q.frames.split(",")] if q.frames else schedule(q.shot, q.pas)[i::n]; expose(st, fr, q.out or FRAMES / q.shot, q.develop)
