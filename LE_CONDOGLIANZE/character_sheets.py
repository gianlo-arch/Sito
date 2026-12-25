"""Reference sheets of the four principals: front, three quarters, profile, full figure, in one hard key and a weak sky."""
import sys, warnings; warnings.filterwarnings("ignore")
import bpy, math, numpy as np, cv2
from mathutils import Vector
from config import PREVIEWS, SCENES
WHO = {"bianca": ("BIANCA", "49 anni, la vedova"), "lidia": ("LIDIA", "29 anni, l'attrice"), "alberto": ("ALBERTO", "61 anni"), "vittorio": ("VITTORIO", "58 anni, nella fotografia")}
def shoot(who, size=560, spp=16, threads=1):
    import cast, compositing as cp, rendering as R, facial_animation as fa; from body_animation import Rig, Pose
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; h = getattr(cast, who)(); r = Rig(h); P = Pose(arm={"L": (80, 8, 16), "R": (80, 8, 16)}); r.key(0, P); r.bake(); fa.bake_face(h, r, [0], speech=False, expr={"mouth-corner-puller": .5, "mouth-elevation": .1} if who == "vittorio" else {})
    L = bpy.data.lights.new("key", "SUN"); L.energy = 4.2; L.color = (1, .92, .80); L.angle = .012; o = bpy.data.objects.new("key", L); o.rotation_euler = (math.radians(52), 0, math.radians(-42)); S.collection.objects.link(o)
    w = bpy.data.worlds.new("w"); S.world = w; b = w.node_tree.nodes.new("ShaderNodeBackground"); q = w.node_tree.nodes.new("ShaderNodeOutputWorld"); w.node_tree.links.new(b.outputs[0], q.inputs[0]); b.inputs[0].default_value = (.50, .54, .60, 1); b.inputs[1].default_value = .8
    c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); S.collection.objects.link(co); S.camera = co; e = h.eyec; fz = float(e[2]); im = []; R.settings(100, spp, threads, blur=False, w=size, h=size)
    for p, g, f, a in ((e + [0, -1.3, -.02], e + [0, 0, -.055], 92, 1), (e + [.80, -.86, .02], e + [0, .04, -.045], 88, 1), (e + [1.2, -.02, .02], e + [0, .085, -.045], 92, 1), (np.array([.7, -4.6, 1.2]), np.array([0, 0, fz * .53]), 80, .62)):
        co.location = p; co.rotation_euler = (Vector(g) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); c.lens = f; S.render.resolution_x = int(size * a); S.render.filepath = str(PREVIEWS / f"_{who}.exr"); bpy.ops.render.render(write_still=True); im.append(cp.grade(cp.tone(cp.read_exr(S.render.filepath))))
    (PREVIEWS / f"_{who}.exr").unlink(); cp.write_png(PREVIEWS / f"_{who}.png", np.hstack(im))
def assemble():
    from PIL import Image, ImageDraw, ImageFont; F = lambda s: ImageFont.truetype("/usr/share/fonts/opentype/didot/GFSDidot.otf", s); rows = []
    for k, (n, t) in WHO.items():
        im = Image.open(PREVIEWS / f"_{k}.png").convert("RGB"); d = ImageDraw.Draw(im); d.text((22, 16), n, font=F(34), fill=(232, 222, 200)); d.text((24, 58), t, font=F(18), fill=(190, 180, 160)); im.save(PREVIEWS / f"scheda_{n}.png"); rows.append(np.array(im))
    cv2.imwrite(str(PREVIEWS / "schede_personaggi.png"), np.vstack(rows)[..., ::-1])
if __name__ == "__main__":
    PREVIEWS.mkdir(exist_ok=True); assemble() if sys.argv[1] == "assemble" else shoot(sys.argv[1], *[int(x) for x in sys.argv[2:]])
