"""The photograph: a real beach set at the Argentario, summer 1971, rendered once.

The complete print is rendered first; Bianca's cut copy uses the very same file and only
scissors the geometry (props.photo(cropped=True)).
"""
import sys, math, numpy as np, bpy
from mathutils import Vector
import materials as mt
from materials import G, srgb
from config import TEXTURES
from surfaces import Surf, grid_faces

W, H = 1536, 1064
def sea():
    me = bpy.data.meshes.new("sea"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [[0, 1, 2, 3]]); o = bpy.data.objects.new("sea", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("Ocean", "OCEAN"); m.geometry_mode = "GENERATE"; m.repeat_x = 5; m.repeat_y = 5; m.spatial_size = 42; m.resolution = m.viewport_resolution = 13; m.wave_scale = .42; m.wind_velocity = 6.5; m.choppiness = .9; m.random_seed = 4; m.time = 3.2; m.use_foam = True; m.foam_layer_name = "foam"; m.foam_coverage = .12
    g = G("SEA"); p = g.new("ShaderNodeNewGeometry", None).outputs["Position"]; y = g.new("ShaderNodeSeparateXYZ", None, Vector=p).outputs[1]
    c = g.mix(g.step(y, 5, 26), srgb("4aa79c"), srgb("0f4f66")); c = g.mix(g.step(y, 30, 120), c, srgb("123c5c")); f = g.math("MULTIPLY", g.step(g.attr("foam"), .05, .7), .8); shore = g.math("MULTIPLY", g.step(g.math("ADD", y, g.math("MULTIPLY", g.noise(p, .8, 4), 2.2)), 6.3, 5.2), .9)
    c = g.mix(g.math("MAXIMUM", f, shore), c, srgb("eef2ea")); g.done(g.bsdf(Base_Color=c, Roughness=.08, Specular_IOR_Level=.5, Normal=g.bump(g.noise(p, 5, 4, .6, .6), .35, .05))); me.materials.append(g.m); o.location = (-10, 5.0, -.06)
    far = bpy.data.meshes.new("sea.far"); far.from_pydata([(-3000, 60, -.35), (3000, 60, -.35), (3000, 2600, -.35), (-3000, 2600, -.35)], [], [[0, 1, 2, 3]]); far.materials.append(mt.simple("SEA.far", "1d4e6a", .35)); bpy.context.scene.collection.objects.link(bpy.data.objects.new("sea.far", far)); return o

def headland():
    n, k = 220, 70; x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k), indexing="ij"); r = np.random.default_rng(5); z = 95 * np.exp(-((x + .42) / .42) ** 2) + 58 * np.exp(-((x - .20) / .30) ** 2) + 20 * np.exp(-((x - .60) / .14) ** 2)
    for o in range(7):
        f = 2.2 * 1.9 ** o; a = 15 / 1.75 ** o; th = r.uniform(0, 6.28, 4); z = z + a * sum(np.sin(f * (np.cos(q) * x * 3 + np.sin(q) * y * 2) + q * 5) for q in th) * .5
    z = z * np.sin(np.pi * np.clip(y * .9 + .02, 0, 1)) ** .75 - 1; z = np.maximum(z, -.2); P = np.stack([x * 420 - 60, 620 + y * 260, z], -1).reshape(-1, 3); g = G("MACCHIA"); geo = g.new("ShaderNodeNewGeometry", None); p = geo.outputs["Position"]; nz = g.new("ShaderNodeSeparateXYZ", None, Vector=geo.outputs["Normal"]).outputs[2]; hz = g.new("ShaderNodeSeparateXYZ", None, Vector=p).outputs[2]
    c = g.mix(g.noise(p, .06, 6, .7), srgb("5c7350"), srgb("7f8a5c")); c = g.mix(g.step(g.math("ADD", hz, g.math("MULTIPLY", g.noise(p, .05, 4), 14.0)), 20, 8), c, srgb("c0ab88")); c = g.mix(.46, c, srgb("9db4c4")); g.done(g.bsdf(Base_Color=c, Roughness=1.))
    return Surf(P, grid_faces(n, k)).build("argentario", None, g.m, 0)

def sand():
    x, y = np.meshgrid(np.linspace(-14, 14, 260), np.linspace(-8, 7, 180), indexing="ij"); r = np.random.default_rng(1); z = .035 * np.sin(x * 2.1 + np.sin(y * 1.7)) * np.sin(y * 2.6 + 1) + .02 * np.sin(x * 5.2 + y * 3.1) + .16 * np.clip((3.2 - y) / 6, 0, 1) - .055 * np.clip(y - 3.4, 0, 9)
    for _ in range(150): a, b, d = r.uniform(-7, 7), r.uniform(-5, 3), r.uniform(.05, .11); z -= .03 * np.exp(-(((x - a) / d) ** 2 + ((y - b) / (d * 1.6)) ** 2))
    g = G("SAND"); p = g.new("ShaderNodeNewGeometry", None).outputs["Position"]; yy = g.new("ShaderNodeSeparateXYZ", None, Vector=p).outputs[1]; wet = g.step(g.math("ADD", yy, g.math("MULTIPLY", g.noise(p, .7, 3), 1.2)), 3.4, 4.3); c = g.mix(g.noise(p, 3, 5), srgb("e3cda2"), srgb("cdb283")); c = g.mix(g.math("MULTIPLY", g.noise(p, 260, 2, .7), .4), c, srgb("a98d62")); c = g.mix(wet, c, srgb("8f7650"))
    g.done(g.bsdf(Base_Color=c, Roughness=g.math("MULTIPLY_ADD", wet, -.55, .92), Normal=g.bump(g.noise(p, 38, 5, .7), .5, .02))); return Surf(np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(260, 180)).build("sand", None, g.m, 1)

def parasol(x, y, c1="c23b22", c2="ece3cd", tilt=8):
    n, m = 32, 6; a = np.linspace(0, 2 * np.pi, n, endpoint=False); rows = [np.stack([r * np.cos(a), r * np.sin(a), 2.15 - .48 * (r / 1.0) ** 1.7 - .02 * np.cos(8 * a) * r], 1) for r in np.linspace(.02, 1.05, m)]; g = G("PARASOL" + c1); q = g.new("ShaderNodeTexCoord", 3); s = g.new("ShaderNodeSeparateXYZ", None, Vector=q); ang = g.math("ARCTAN2", s.outputs[1], s.outputs[0])
    if g.fresh: g.done(g.bsdf(Base_Color=g.mix(g.math("GREATER_THAN", g.math("SINE", g.math("MULTIPLY", ang, 8.0)), 0.0), srgb(c1), srgb(c2)), Roughness=.8, Transmission_Weight=.0, Subsurface_Weight=.0))
    from automobile import tube; o = Surf(np.concatenate(rows), grid_faces(m, n, close=True)).build("parasol", None, g.m, 1, .003); p = tube("pole", [(0, 0, 0), (0, 0, 2.17)], .018, mt.simple("POLE", "d9d2c0", .5), 10)
    for k in (o, p): k.location = (x, y, .05); k.rotation_euler = (math.radians(tilt), math.radians(-tilt * .5), 0)

def build():
    import lighting, cast, facial_animation as fa; from body_animation import Rig, Pose
    lighting.sky(54, -62, .13, 4.4, 1.2); sea(); headland(); sand(); parasol(-3.6, 2.0); parasol(3.9, 1.0, "2c6a7a"); parasol(6.2, 2.6, "d59a2a", tilt=-6)
    v = cast.vittorio(); a = cast.alberto()
    for k in ("tie", "knot"): bpy.data.objects.remove(a.ob.pop(k))
    rv, ra = Rig(v), Rig(a); z = .13; sv = np.array([-.205, -.035, z]); sa = np.array([.175, .045, z]); shR = rv.world(Pose(pos=sv, yaw=8, spine=(-3, 4, 0)), "upperarm01.R"); ank = lambda r, p, x, y, yw: dict(p=np.array([p[0] + x, p[1] + y, z + r.H["foot.L"][2] + r.heel * .8]), yaw=yw)
    # Each has an arm behind the other's back. Alberto's fingers rest on the far shoulder and will survive the scissors; Vittorio is not laughing at the lens: he is laughing at Alberto
    Pv = Pose(pos=sv, yaw=8, spine=(-4, 4, 2), neck=(-2, 5, 13), head=(-4, 7, 17), hip=np.array([.012, 0, -.012]), pelvis=(-3, -2, 0), breath=.6, hand=dict(L=dict(p=sa + [.150, .175, 1.050], f=(.42, -.90, -.05), n=(-.9, -.4, 0), pole=(-.1, 1, -.5)), R=dict(p=sv + [-.225, -.045, 1.015], f=(.80, -.30, -.50), n=(1, .3, .1), pole=(-1, .35, -.2))), fingers=dict(L="flat", R="relax"), foot=dict(L=ank(rv, sv, .12, -.02, 8), R=ank(rv, sv, -.13, .01, -14)))
    Pa = Pose(pos=sa, yaw=-10, spine=(2, -5, -2), neck=(3, -6, 2), head=(4, -9, 4), hip=np.array([0, 0, -.006]), hand=dict(R=dict(p=shR + [.004, .012, .062], f=(-.42, -.52, -.74), n=(.10, .76, -.62), pole=(.0, .9, -.5)), L=None), arm=dict(L=(78, 6, 16), R=(70, 0, 10)), fingers=dict(R="relax", L="relax"), foot=dict(L=ank(ra, sa, .12, 0, 9), R=ank(ra, sa, -.09, .01, -6)))
    cam = np.array([.03, -3.6, 1.46]); Pa.gaze = cam; Pv.gaze = ra.world(Pa, "head") + [0, -.12, .07]
    import os
    if os.environ.get("ANELLO"): import props; props.signet(a, ra, "R", 1.22)                                     # the ring of the second cut
    for r, P in ((rv, Pv), (ra, Pa)): r.key(0, P); r.key(1, P); r.bake(); print("reach", r.log)
    fa.bake_face(v, rv, [0, 1], {fa.C: 1.0, fa.O: .26, "mouth-upward-retraction": .35, "eye-*-slit": .55, "eyebrows-*-up": .25}, speech=False); fa.bake_face(a, ra, [0, 1], {fa.C: 1.0, fa.O: .05, "eye-*-slit": .45, "eyebrows-*-up": .15}, speech=False)
    S = bpy.context.scene; c = bpy.data.cameras.new("photo"); o = bpy.data.objects.new("photo", c); S.collection.objects.link(o); S.camera = o; c.lens = 69; c.clip_end = 3000; o.location = cam; o.rotation_euler = (Vector((.0, 0, 1.345)) - Vector(cam)).to_track_quat("-Z", "Y").to_euler(); c.dof.use_dof = True; c.dof.focus_distance = 3.55; c.dof.aperture_fstop = 8

def finish(raw, out, k3=1):
    """Faded chromogenic print: raised blacks, magenta-yellow shift, soft focus, deckled white border and handling marks."""
    import cv2; im = (raw if isinstance(raw, np.ndarray) else cv2.imread(str(raw), cv2.IMREAD_UNCHANGED))[..., :3].astype(np.float32) / 65535; h, w = im.shape[:2]; im = cv2.GaussianBlur(im, (0, 0), 1.3 * k3 ** .5) * .8 + cv2.GaussianBlur(im, (0, 0), 9 * k3) * .2; r = np.random.default_rng(1); b, g, k = cv2.split(im); f = lambda x, lo, hi, gm: lo + (hi - lo) * np.clip(x, 0, 1) ** gm
    im = np.dstack([f(b, .14, .80, 1.05), f(g, .085, .93, .98), f(k, .10, 1.0, .90)]); y, x = np.mgrid[0:h, 0:w]; vg = 1 - .26 * (((x / w - .5) ** 2 + (y / h - .5) ** 2) * 2) ** 1.2; im *= vg[..., None]; n = cv2.GaussianBlur(r.normal(0, 1, (h, w, 3)).astype(np.float32), (0, 0), 1.1 * k3 ** .6); im += n * .035 * k3 ** .6; B = int(w * .040); cv = np.ones((h + 2 * B, w + 2 * B, 3), np.float32) * np.array([.80, .885, .92], np.float32); cv[B:-B, B:-B] = im
    H2, W2 = cv.shape[:2]; Y, X = np.mgrid[0:H2, 0:W2]; stain = cv2.GaussianBlur(r.random((H2 // 16 + 1, W2 // 16 + 1)).astype(np.float32), (0, 0), 5); stain = cv2.resize((stain - stain.min()) / np.ptp(stain), (W2, H2), interpolation=cv2.INTER_CUBIC); cv *= 1 - .10 * np.clip(stain - .5, 0, 1)[..., None] * np.array([1.6, 1.0, .7]); 
    for _ in range(7): p, q = r.integers(0, [W2, H2]), r.integers(-70, 70, 2); cv2.line(cv, tuple(int(v) for v in p), tuple(int(v) for v in p + q), (.72, .80, .86), k3, cv2.LINE_AA)
    crease = np.exp(-((X + Y * .55 - W2 * .17) / 2.2 / k3) ** 2) * (Y > H2 * .74); cv = cv * (1 - .35 * crease[..., None]) + .32 * crease[..., None] * np.array([.8, .88, .92]); cv = (np.clip(cv, 0, 1) * 255).astype(np.uint8); cv2.putText(cv, "AGO 71", (int(W2 * .855), int(H2 - B * .32)), cv2.FONT_HERSHEY_PLAIN, 1.9 * k3, (107, 115, 128), 2 * k3, cv2.LINE_AA); cv2.imwrite(str(out), cv)

if __name__ == "__main__":
    q = float(sys.argv[1]) if len(sys.argv) > 1 else 1.; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 64; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; build()
    S.render.threads_mode = "FIXED"; S.render.threads = 3; S.render.engine = "CYCLES"; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.cycles_curves.shape = "RIBBONS"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = -.30; S.render.resolution_x, S.render.resolution_y = W, H; S.render.resolution_percentage = int(q * 100); S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_depth = "16"; raw = TEXTURES / "fotografia_mano_intera_raw.png"; S.render.filepath = str(raw); S.frame_set(1); b = [float(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    if b: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = b; raw = TEXTURES / "fotografia_mano_raw.png"; S.render.filepath = str(raw); bpy.ops.render.render(write_still=True); import cv2      # the hand again, three times finer, set back into the print
    if b: P = cv2.imread(str(raw), cv2.IMREAD_UNCHANGED)[..., :3]; k3 = int(round(q)); A = cv2.resize(cv2.imread(str(TEXTURES / "fotografia_mano_intera_raw.png"), cv2.IMREAD_UNCHANGED)[..., :3], (W * k3, H * k3), interpolation=cv2.INTER_CUBIC); x0, y0 = int(round(b[0] * W * k3)), int(round((1 - b[3]) * H * k3)); y0 = min(y0, A.shape[0] - P.shape[0]); m = np.zeros(P.shape[:2], np.float32); m[30:-30, 30:-30] = 1; m = cv2.GaussianBlur(m, (0, 0), 12)[..., None]; s_ = A[y0:y0 + P.shape[0], x0:x0 + P.shape[1]]; s_[:] = (s_ * (1 - m) + P * m).astype(A.dtype); finish(A, TEXTURES / "fotografia_mano_grande.png", k3); sys.exit()
    S.frame_set(1); bpy.ops.render.render(write_still=True); finish(raw, TEXTURES / "fotografia_mano.png")
