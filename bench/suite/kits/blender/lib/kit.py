"""bpy helpers for the ERNIE Blender kit (MIT). Cycles runs on the eGPU under blender-egpu, else on the CPU.

Run inside Blender:  blender -b --factory-startup -P script.py
In a script next to this kit:
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
    import kit

One world unit is one metre, Z is up. Cycles uses the eGPU when Blender was started
with blender-egpu (env KIT_EGPU=1), otherwise the CPU; Workbench also works.
EEVEE/OptiX (and asking for HIP by name) raise KitError: the device is chosen for you.
"""
import math
import os
import time

import bpy
import bmesh
from mathutils import Vector

__all__ = [
    "KitError", "GPU_ENGINES", "CPU_ENGINES", "reset_scene", "setup_render",
    "make_material", "make_textured_material", "add_ground", "add_box",
    "add_cylinder", "add_pyramid_roof", "add_bevel", "add_world_sky", "add_sun",
    "add_area_light", "add_three_point", "aim_at", "add_camera", "add_camera_path",
    "bbox_report", "format_size", "fit_distance", "save_blend", "render_still",
    "estimate_render_time", "scene_stats",
]

GPU_ENGINES = {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "EEVEE", "OPTIX", "HIP",
               "CUDA", "VULKAN", "METAL"}
CPU_ENGINES = {"CYCLES", "BLENDER_WORKBENCH"}


class KitError(RuntimeError):
    pass


def _scene():
    return bpy.context.scene


def reset_scene():
    """Empty scene, metric units, 1 unit = 1 m."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = _scene()
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    return sc


def _cycles_device():
    """'GPU' (HIP on the eGPU, no HIP-RT) under blender-egpu, else 'CPU'."""
    if os.environ.get("KIT_EGPU") != "1":
        return "CPU"
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "HIP"
        p.refresh_devices()
        if hasattr(p, "use_hiprt"):
            p.use_hiprt = False
        hip = [d for d in p.devices if d.type == "HIP"]
        for d in p.devices:
            d.use = d.type == "HIP"
        if hip:
            print(f"kit: Cycles on GPU ({hip[0].name})", flush=True)
            return "GPU"
        why = "no /dev/kfd (GPU not passed into this sandbox)" if not os.path.exists("/dev/kfd") else "no HIP device found"
        print(f"kit: WARNING GPU requested but {why}; rendering on CPU (slower)", flush=True)
    except Exception as e:
        print(f"kit: GPU setup failed ({e}); using CPU", flush=True)
    return "CPU"


def setup_render(engine="CYCLES", samples=32, res=(1280, 720), percentage=100,
                 denoise=False, bounces=None):
    """Set engine/resolution; Cycles goes on the eGPU under blender-egpu, else the CPU."""
    eng = engine.upper()
    if eng in GPU_ENGINES or eng.startswith("BLENDER_EEVEE"):
        raise KitError(
            f"{engine!r} is not supported here. Use engine='CYCLES' (the kit picks the "
            f"eGPU or CPU for you) or engine='BLENDER_WORKBENCH'.")
    if eng not in CPU_ENGINES:
        raise KitError(f"unknown engine {engine!r}; use CYCLES or BLENDER_WORKBENCH")
    sc = _scene()
    sc.render.engine = eng
    sc.render.resolution_x, sc.render.resolution_y = int(res[0]), int(res[1])
    sc.render.resolution_percentage = int(percentage)
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    sc.render.threads_mode = "AUTO"
    if eng == "CYCLES":
        sc.cycles.device = _cycles_device()
        sc.cycles.samples = int(samples)
        sc.cycles.use_adaptive_sampling = True
        try:
            sc.cycles.use_denoising = bool(denoise)
        except Exception:
            pass
        if bounces is not None:
            sc.cycles.max_bounces = int(bounces)
    return sc


def make_material(name, base=(0.8, 0.8, 0.8, 1.0), rough=0.5, metallic=0.0,
                  emission=None, emission_strength=0.0, specular=None):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def put(sock, val):
        if sock in bsdf.inputs:
            bsdf.inputs[sock].default_value = val

    put("Base Color", base)
    put("Roughness", rough)
    put("Metallic", metallic)
    if specular is not None:
        put("Specular IOR Level", specular)
    if emission is not None:
        put("Emission Color", emission)
        put("Emission Strength", emission_strength)
    return mat


def make_textured_material(name, diff_path, rough_path=None, base=(1, 1, 1, 1),
                           metallic=0.0):
    mat = make_material(name, base=base, rough=0.5, metallic=metallic)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    diff = nt.nodes.new("ShaderNodeTexImage")
    diff.image = bpy.data.images.load(diff_path, check_existing=True)
    diff.image.colorspace_settings.name = "sRGB"
    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    if rough_path:
        rgh = nt.nodes.new("ShaderNodeTexImage")
        rgh.image = bpy.data.images.load(rough_path, check_existing=True)
        rgh.image.colorspace_settings.name = "Non-Color"
        nt.links.new(rgh.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_ground(size=20.0, z=0.0, name="Ground", mat=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.object
    o.name = name
    if mat:
        o.data.materials.append(mat)
    return o


def add_box(name, size=(1, 1, 1), loc=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        o.data.materials.append(mat)
    return o


def add_cylinder(name, radius=0.3, depth=3.0, loc=(0, 0, 0), vertices=32, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, vertices=vertices,
                                        location=loc)
    o = bpy.context.object
    o.name = name
    if mat:
        o.data.materials.append(mat)
    return o


def add_pyramid_roof(name, base=6.4, height=1.5, loc=(0, 0, 0), mat=None):
    """Four-sided pyramid, base `base` x `base` with edges parallel to X/Y."""
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=base / math.sqrt(2.0),
                                    radius2=0.0, depth=height, location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler[2] = math.radians(45.0)
    bpy.ops.object.transform_apply(rotation=True)
    if mat:
        o.data.materials.append(mat)
    return o


def add_bevel(obj, width=0.05, segments=3):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    return m


def add_world_sky(hdri=None, color=(0.05, 0.07, 0.12, 1.0), strength=1.0):
    sc = _scene()
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if hdri:
        img = bpy.data.images.load(hdri, check_existing=True)
        img.colorspace_settings.name = "Linear Rec.709"
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = img
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    return w


def aim_at(obj, target):
    d = Vector(target) - obj.location
    if d.length == 0.0:
        raise KitError(f"{obj.name!r} cannot aim at its own location")
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def add_sun(name="Sun", energy=3.0, angle_deg=2.0, direction=(-1, -1, -1),
            loc=(0, 0, 10)):
    li = bpy.data.lights.new(name, "SUN")
    li.energy = energy
    li.angle = math.radians(angle_deg)
    o = _link(bpy.data.objects.new(name, li))
    o.location = loc
    aim_at(o, Vector(loc) + Vector(direction))
    return o


def add_area_light(name, loc, energy, size, target):
    li = bpy.data.lights.new(name, "AREA")
    li.energy = energy
    li.size = size
    o = _link(bpy.data.objects.new(name, li))
    o.location = loc
    aim_at(o, target)
    return o


def add_three_point(target=(0, 0, 1), dist=8.0, key=1200.0, fill=400.0, rim=900.0):
    t = Vector(target)
    key_o = add_area_light("Key", t + Vector((1.0, -1.0, 1.0)).normalized() * dist,
                           key, dist * 0.6, t)
    fill_o = add_area_light("Fill", t + Vector((-1.0, -0.6, 0.3)).normalized() * dist,
                            fill, dist * 0.8, t)
    rim_o = add_area_light("Rim", t + Vector((0.3, 1.0, 0.8)).normalized() * dist,
                           rim, dist * 0.5, t)
    return key_o, fill_o, rim_o


def add_camera(name="Cam", loc=(9, -9, 5), target=(0, 0, 2.5), lens=50.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = 36.0
    o = _link(bpy.data.objects.new(name, cam))
    o.location = loc
    aim_at(o, target)
    _scene().camera = o
    return o


def add_camera_path(name, target=(0, 0, 2.5), radius=14.0, height=4.0, frames=240,
                    start_deg=0.0, end_deg=360.0, lens=50.0):
    """Orbit the camera once, keyframed every frame so rotation is inspectable."""
    sc = _scene()
    sc.frame_start = 1
    sc.frame_end = max(int(frames), 2)
    cam = add_camera(name, loc=(target[0], target[1] - radius, target[2] + height),
                     target=target, lens=lens)
    t = Vector(target)
    n = sc.frame_end
    for f in range(1, n + 1):
        az = math.radians(start_deg + (end_deg - start_deg) * (f - 1) / max(n - 1, 1))
        cam.location = (t.x + radius * math.sin(az), t.y - radius * math.cos(az),
                        t.z + height)
        aim_at(cam, t)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    return cam


def bbox_report(objs=None):
    """World-space bounding box, counts and triangle total over mesh objects."""
    if objs is None:
        objs = [o for o in _scene().objects if o.type == "MESH"]
    objs = [o for o in objs if o.type == "MESH"]
    if not objs:
        raise KitError("no mesh objects to measure")
    mn = Vector((1e18, 1e18, 1e18))
    mx = Vector((-1e18, -1e18, -1e18))
    tris = verts = 0
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)))
            mx = Vector((max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)))
        me = o.data
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        verts += len(me.vertices)
    return {"min": mn, "max": mx, "size": mx - mn, "center": (mn + mx) / 2.0,
            "objects": len(objs), "tris": tris, "verts": verts}


def format_size(rep):
    s = rep["size"]
    return (f"{s.x:.3f} m wide (x) x {s.y:.3f} m deep (y) x {s.z:.3f} m tall (z), "
            f"centre ({rep['center'].x:.3f}, {rep['center'].y:.3f}, {rep['center'].z:.3f}), "
            f"{rep['objects']} objects, {rep['tris']} tris")


def fit_distance(radius, lens=50.0, sensor=36.0, aspect=1.0, margin=1.15):
    """Camera distance that frames a sphere of `radius` in the narrower axis."""
    sensor_h = sensor / max(aspect, 1e-6)
    fov_y = 2.0 * math.atan(sensor_h / (2.0 * lens))
    return radius / math.tan(fov_y / 2.0) * margin


def save_blend(path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def render_still(path):
    sc = _scene()
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def estimate_render_time(target_res, target_samples, engine="CYCLES",
                         test_res=(320, 180), test_samples=8, outdir=None):
    """Render one tiny test frame and project the full-render time (rough, ~2x)."""
    outdir = outdir or os.path.dirname(os.path.abspath(bpy.data.filepath)) or "."
    os.makedirs(outdir, exist_ok=True)
    setup_render(engine=engine, samples=test_samples, res=test_res, percentage=100)
    test_path = os.path.join(outdir, "_estimate.png")
    t0 = time.time()
    render_still(test_path)
    dt = time.time() - t0
    px = (target_res[0] * target_res[1]) / float(test_res[0] * test_res[1])
    est = dt * px * (target_samples / float(test_samples))
    try:
        os.remove(test_path)
    except OSError:
        pass
    return est, dt


def scene_stats():
    """Manifold/overlap/aim checks used by tools/inspect.py."""
    meshes = [o for o in _scene().objects if o.type == "MESH"]
    boxes = {}
    stats = {"objects": len(_scene().objects), "meshes": len(meshes), "pairs": []}
    for o in meshes:
        me = o.data
        me.calc_loop_triangles()
        bm = bmesh.new()
        bm.from_mesh(me)
        boundary = sum(1 for e in bm.edges if e.is_boundary)
        nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
        mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
        boxes[o.name] = (o, mn, mx)
        stats.setdefault("detail", []).append(
            {"name": o.name, "tris": len(me.loop_triangles),
             "boundary": boundary, "nonmanifold": nonmanifold})
    for i, (na, (oa, mna, mxa)) in enumerate(boxes.items()):
        for nb, (ob, mnb, mxb) in list(boxes.items())[i + 1:]:
            lo = Vector((max(mna.x, mnb.x), max(mna.y, mnb.y), max(mna.z, mnb.z)))
            hi = Vector((min(mxa.x, mxb.x), min(mxa.y, mxb.y), min(mxa.z, mxb.z)))
            d = hi - lo
            if d.x > 1e-4 and d.y > 1e-4 and d.z > 1e-4:
                stats["pairs"].append({"a": na, "b": nb,
                                       "depth": tuple(round(v, 4) for v in d)})
    return stats
