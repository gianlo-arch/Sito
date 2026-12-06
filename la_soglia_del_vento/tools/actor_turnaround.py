"""Gate personaggi: costruisce i 3 attori e renderizza front / 3q / profile / ecu135 in qa_stills/."""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import common as C  # noqa: E402
from lib import actors as A  # noqa: E402
from lib import posing as P  # noqa: E402

only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
which = [a for a in only if a in A.DESIGNS] or list(A.DESIGNS)
views = [a for a in only if a in ("front", "3q", "profile", "ecu135", "body")] or ["front", "3q", "profile", "ecu135"]

C.enable_addons()
bpy.ops.wm.read_factory_settings(use_empty=True)
C.enable_addons()
sc = C.setup_render(samples=8)
sc.render.resolution_percentage = 50
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = C.hexrgb("#8a7f95")
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
sun.data.energy = 3.2
sun.data.color = C.hexrgb("#ffd3a0")[:3]
sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(58), 0, math.radians(150))
sc.collection.objects.link(sun)
rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "SUN"))
rim.data.energy = 1.2
rim.data.color = C.hexrgb("#9cc6ff")[:3]
rim.rotation_euler = (math.radians(75), 0, math.radians(-20))
sc.collection.objects.link(rim)

cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
sc.collection.objects.link(cam)
sc.camera = cam
LA, LAM = C.setup_lineart()

out = C.ROOT / "qa_stills"
out.mkdir(exist_ok=True)
for key in which:
    t = time.time()
    act = A.build_actor(key)
    A.place(act, (0, 0), 0)
    P.rest_pose(act)
    print(f"[{key}] costruito in {time.time() - t:.1f}s")
    for o in bpy.data.objects:
        if o.name.startswith("ACT_") or (o.users_collection and o.users_collection[0].name.startswith("ACT_")):
            o.hide_render = not o.users_collection[0].name == f"ACT_{key}"
    bpy.context.view_layer.update()
    head = act.rig.matrix_world @ act.rig.pose.bones["head"].head
    eye_mid = act.rig.matrix_world @ ((act.rig.pose.bones["eye.L"].head + act.rig.pose.bones["eye.R"].head) / 2)
    for v in views:
        # l'attore guarda verso +Y: la camera frontale sta a +Y
        if v == "body":
            lens, dist, az, tgt, el = 35, 4.6, 0, Vector((0, 0, 0.95)), 0.0
        elif v == "front":
            lens, dist, az, tgt, el = 85, 2.2, 0, head + Vector((0, 0, 0.0)), 0.0
        elif v == "3q":
            lens, dist, az, tgt, el = 85, 2.2, 35, head, 0.02
        elif v == "profile":
            lens, dist, az, tgt, el = 85, 2.2, 90, head, 0.0
        else:
            lens, dist, az, tgt, el = 135, 0.95, 4, eye_mid, 0.0
        a = math.radians(az)
        pos = tgt + Vector((math.sin(a) * dist, math.cos(a) * dist, el * dist))
        cam.location = pos
        cam.data.lens = lens
        cam.data.sensor_width = 36
        cam.data.clip_start = 0.02
        d = (tgt - pos)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        LAM.radius = C.line_radius_for(lens, dist if v != 'body' else dist, 2.4 if v != 'ecu135' else 3.0)
        f = out / f"actor_{key}_{v}.png"
        sc.render.filepath = str(f)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"  {v}: {time.time() - t:.1f}s -> {f.name}")
bpy.ops.wm.save_as_mainfile(filepath=str(C.ROOT / "cache" / "actors_test.blend"))
