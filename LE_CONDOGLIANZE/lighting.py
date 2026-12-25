"""Sun, Nishita atmosphere and practical fills - late September, mid afternoon."""
import bpy, math
import numpy as np
from mathutils import Vector

SUN_EL, SUN_AZ = 33.0, -128.0            # azimuth measured from +X; the light rakes in from the south-west
def sun_dir(el=SUN_EL, az=SUN_AZ):
    e, a = math.radians(el), math.radians(az); return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))

def sky(el=SUN_EL, az=SUN_AZ, strength=.11, sun=4.6, haze=1.6):
    S = bpy.context.scene; w = bpy.data.worlds.new("LC.sky"); S.world = w; t = w.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputWorld"); b = t.nodes.new("ShaderNodeBackground"); k = t.nodes.new("ShaderNodeTexSky")
    types = [e.identifier for e in k.bl_rna.properties["sky_type"].enum_items]; k.sky_type = next(x for x in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA") if x in types); k.sun_disc = False
    k.sun_elevation = math.radians(el); k.sun_rotation = math.radians(90 - az); k.altitude = 60
    for a, v in (("air_density", 1.15), ("dust_density", haze), ("aerosol_density", haze), ("ozone_density", 1.7)):
        if hasattr(k, a): setattr(k, a, v)
    # Italian colour stocks of the period render the zenith slightly towards green-grey
    m = t.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MULTIPLY"; m.inputs[0].default_value = 1; m.inputs[7].default_value = (1.04, 1.0, .90, 1)
    t.links.new(k.outputs[0], m.inputs[6]); t.links.new(m.outputs[2], b.inputs[0]); b.inputs[1].default_value = strength; t.links.new(b.outputs[0], o.inputs[0])
    L = bpy.data.lights.new("sun", "SUN"); L.energy = sun; L.color = (1.0, .905, .765); L.angle = math.radians(.53); q = bpy.data.objects.new("sun", L); S.collection.objects.link(q); q.rotation_euler = sun_dir(el, az).to_track_quat("Z", "Y").to_euler(); return q

def area(name, loc, target, size, power, color=(1, 1, 1), sy=None, vis=False):
    L = bpy.data.lights.new(name, "AREA"); L.shape = "RECTANGLE"; L.size = size; L.size_y = sy or size; L.energy = power; L.color = color; o = bpy.data.objects.new(name, L); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat("Z", "Y").to_euler(); o.visible_camera = vis; o.visible_glossy = vis; return o
