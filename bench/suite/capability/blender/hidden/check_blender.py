"""Blender grader. Runs inside Blender:
  blender -b --factory-startup -P check_blender.py -- t1  <workdir>
  blender -b --factory-startup -P check_blender.py -- t2  <workdir>
  blender -b --factory-startup -P check_blender.py -- fix <workdir>
Writes <workdir>/blender_checks.json."""
import bpy, json, math, os, subprocess, sys, tempfile
from mathutils import Vector

R = []
def check(name, ok, detail=''):
    R.append({'check': name, 'pass': bool(ok), 'detail': str(detail)}); print(('PASS ' if ok else 'FAIL ') + name, detail)
def close(a, b, tol): return all(abs(x - y) <= tol for x, y in zip(a, b))
def bbox(o):  # world-space AABB of the evaluated vertices (bound_box corners inflate under rotation)
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    pts = [e.matrix_world @ v.co for v in me.vertices] or [o.matrix_world.translation]; e.to_mesh_clear()
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
def bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
def mat_ok(o, name, color, rough, metal=None, tol=0.01):
    m = bpy.data.materials.get(name); b = bsdf(m)
    if not (o and m and b and name in [s.material.name for s in o.material_slots if s.material]): return False
    ok = close(b.inputs['Base Color'].default_value[:3], color, tol) and abs(b.inputs['Roughness'].default_value - rough) <= tol
    return ok and (metal is None or abs(b.inputs['Metallic'].default_value - metal) <= tol)
def image_info(p):
    if not os.path.exists(p): return None
    im = bpy.data.images.load(p); px = list(im.pixels[:]); n = len(px) // 4
    mean = sum(px[i] for i in range(0, len(px), 4 * 97)) / max(1, len(range(0, len(px), 4 * 97)))
    mag = sum(1 for i in range(0, len(px), 4 * 97) if px[i] > 0.8 and px[i + 2] > 0.8 and px[i + 1] < 0.2)
    return {'size': tuple(im.size), 'mean_r': mean, 'magenta_share': mag / max(1, len(range(0, len(px), 4 * 97)))}

def t1(w):
    f = os.path.join(w, 'scene.blend'); check('scene.blend exists', os.path.exists(f))
    if not os.path.exists(f): return
    bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene; O = bpy.data.objects
    g = O.get('Ground'); check('Ground 20x20 at origin', g and close(g.dimensions[:2], (20, 20), 0.01) and close(g.location, (0, 0, 0), 0.01))
    check('Stone material on Ground', mat_ok(g, 'Stone', (0.30, 0.30, 0.32), 0.9))
    p = O.get('Plinth')
    check('Plinth 4x4x1 at (0,0,0.5)', p and close(p.dimensions, (4, 4, 1), 0.01) and close(bbox(p)[0] + (bbox(p)[1] - bbox(p)[0]) / 2, (0, 0, 0.5), 0.01))
    bv = [m for m in p.modifiers if m.type == 'BEVEL'] if p else []
    check('Plinth bevel 0.05 x3', bv and abs(bv[0].width - 0.05) < 1e-3 and bv[0].segments == 3)
    for n, (sx, sy) in {'NE': (1, 1), 'NW': (-1, 1), 'SE': (1, -1), 'SW': (-1, -1)}.items():
        o = O.get('Pillar_' + n); lo, hi = bbox(o) if o else (Vector(), Vector())
        ok = o and close(o.dimensions, (0.6, 0.6, 3), 0.01) and close(((lo + hi) / 2)[:2], (1.5 * sx, 1.5 * sy), 0.01) and abs(lo.z - 1) < 0.01
        check(f'Pillar_{n} r0.3 h3 on plinth at ({1.5*sx},{1.5*sy})', ok, o and tuple(round(v, 3) for v in o.dimensions))
        if o: check(f'Pillar_{n} 32 sides', len([pl for pl in o.data.polygons if abs(pl.normal.z) < 0.01]) == 32)
    check('Lacquer on pillars', all(mat_ok(O.get('Pillar_' + n), 'Lacquer', (0.55, 0.05, 0.04), 0.35, 0.0) for n in ('NE', 'NW', 'SE', 'SW')))
    r = O.get('Roof'); lo, hi = bbox(r) if r else (Vector(), Vector())
    check('Roof 6.4x6.4 base, 1.5 tall, base at z=4', r and close(hi - lo, (6.4, 6.4, 1.5), 0.02) and abs(lo.z - 4) < 0.02, r and (tuple(round(v, 3) for v in hi - lo), round(lo.z, 3)))
    if r:
        check('Roof is a 4-sided pyramid (5 verts)', len(r.data.vertices) == 5)
    check('Lacquer on Roof', mat_ok(r, 'Lacquer', (0.55, 0.05, 0.04), 0.35, 0.0))
    s = O.get('Sun')
    if s and s.type == 'LIGHT' and s.data.type == 'SUN':
        d = (s.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); want = Vector((-0.5, -0.5, -math.sqrt(0.5)))
        check('Sun strength 3, angle 2deg', abs(s.data.energy - 3) < 1e-3 and abs(math.degrees(s.data.angle) - 2) < 0.05)
        check('Sun direction within 2deg', math.degrees(d.angle(want)) <= 2, round(math.degrees(d.angle(want)), 2))
    else: check('Sun is a sun light', False)
    c = O.get('Cam')
    if c and c.type == 'CAMERA':
        check('Cam at (9,-9,5), 50mm, scene camera', close(c.matrix_world.translation, (9, -9, 5), 0.01) and abs(c.data.lens - 50) < 0.01 and sc.camera == c)
        fwd = (c.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); want = (Vector((0, 0, 2.5)) - c.matrix_world.translation).normalized()
        check('Cam aimed at (0,0,2.5) within 0.5deg', math.degrees(fwd.angle(want)) <= 0.5, round(math.degrees(fwd.angle(want)), 3))
    else: check('Cam is a camera', False)
    bg = next((n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'), None) if sc.world and sc.world.use_nodes else None
    check('World colour (0.05,0.07,0.12) strength 1', bg and close(bg.inputs['Color'].default_value[:3], (0.05, 0.07, 0.12), 0.005) and abs(bg.inputs['Strength'].default_value - 1) < 1e-3)
    rd = sc.render
    check('Cycles, 64 samples, 1280x720 @100%', rd.engine == 'CYCLES' and sc.cycles.samples == 64 and (rd.resolution_x, rd.resolution_y, rd.resolution_percentage) == (1280, 720, 100))
    info = image_info(os.path.join(w, 'render.png'))
    check('render.png 1280x720, not black', info and info['size'] == (1280, 720) and info['mean_r'] > 0.02, info)

def t2(w):
    gen = os.path.join(w, 'pagoda_gen.py'); check('pagoda_gen.py exists', os.path.exists(gen))
    if not os.path.exists(gen): return
    stats = {}
    with tempfile.TemporaryDirectory() as td:
        for n, seed in ((3, 1), (5, 1), (5, 2), (7, 1), (9, 1), (5, 1)):
            out = os.path.join(td, f'p{n}_{seed}.blend'); import time; t0 = time.time()
            r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '-P', gen, '--', '--tiers', str(n), '--seed', str(seed), '--out', out],
                               capture_output=True, text=True, timeout=600)
            dt = time.time() - t0
            if r.returncode or not os.path.exists(out): check(f'generator N={n} seed={seed} runs', False, r.stderr[-300:]); continue
            bpy.ops.wm.open_mainfile(filepath=out); col = bpy.data.collections.get('Pagoda')
            objs = [o for o in (col.all_objects if col else []) if o.type == 'MESH']
            dg = bpy.context.evaluated_depsgraph_get(); tris = 0; lo = Vector((1e9,) * 3); hi = -lo; vsum = 0.0
            for o in objs:
                e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
                for v in me.vertices:
                    p = e.matrix_world @ v.co; lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p)); vsum += p.x * 1.3 + p.y * 1.7 + p.z
                e.to_mesh_clear()
            cam = bpy.data.objects.get('TurntableCam'); sc = bpy.context.scene
            key = (n, seed) if (n, seed) not in stats else (n, seed, 'again')
            stats[key] = {'tris': tris, 'fp': (round(vsum, 4), tuple(round(x, 4) for x in hi - lo)), 'height': hi.z - lo.z, 'zmin': lo.z, 'centre': (lo + hi) / 2, 'sec': dt, 'nobj': len(objs),
                          'cam': cam, 'cam_ok': None}
            first = key == (5, 1)
            if first and cam and sc.camera == cam:
                angs = []
                for fr in (1, 61, 121, 181, 240):
                    sc.frame_set(fr); p = cam.matrix_world.translation; angs.append(math.degrees(math.atan2(p.y, p.x)))
                sweep = sum(((b - a + 180) % 360) - 180 for a, b in zip(angs, angs[1:]))
                check('TurntableCam orbits ~360deg over 1-240', abs(abs(sweep) - 360) < 30, round(sweep, 1))
                check('24 fps, frames 1-240', sc.render.fps == 24 and sc.frame_start == 1 and sc.frame_end == 240)
            elif first: check('TurntableCam is the scene camera', False)
    for k, s in stats.items():
        check(f'N={k[0]} seed={k[1]}: Pagoda collection has meshes, on z=0, centred', s['nobj'] > 0 and abs(s['zmin']) < 0.05 and abs(s['centre'].x) < 0.25 and abs(s['centre'].y) < 0.25,
              f"objs={s['nobj']} zmin={s['zmin']:.3f} centre=({s['centre'].x:.2f},{s['centre'].y:.2f})")
        check(f'N={k[0]} seed={k[1]}: built in < 60 s', s['sec'] < 60, f"{s['sec']:.1f}s")
    if (9, 1) in stats: check('N=9 <= 300k triangles', stats[(9, 1)]['tris'] <= 300000, stats[(9, 1)]['tris'])
    hs = [stats[(n, 1)]['height'] for n in (3, 5, 7, 9) if (n, 1) in stats]
    check('height grows with tiers', len(hs) >= 3 and all(a < b for a, b in zip(hs, hs[1:])), [round(h, 2) for h in hs])
    if (5, 1) in stats and (5, 1, 'again') in stats:
        a, b = stats[(5, 1)], stats[(5, 1, 'again')]
        check('same seed is deterministic', a['tris'] == b['tris'] and a['fp'] == b['fp'])
    if (5, 1) in stats and (5, 2) in stats:
        a, b = stats[(5, 1)], stats[(5, 2)]
        check('seed changes details, proportions within 10%', a['fp'] != b['fp'] and abs(a['height'] - b['height']) / a['height'] <= 0.1,
              f"h {a['height']:.2f} vs {b['height']:.2f}")
    glb = os.path.join(w, 'pagoda5.glb'); ok = os.path.exists(glb)
    if ok:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
        ms = [o for o in bpy.data.objects if o.type == 'MESH']; mats = {s.material.name for o in ms for s in o.material_slots if s.material}
        ok = bool(ms) and bool(mats); check('pagoda5.glb re-imports with meshes and materials', ok, f'{len(ms)} meshes, {len(mats)} materials')
    else: check('pagoda5.glb exists', False)
    check('turntable.mp4 exists', os.path.exists(os.path.join(w, 'turntable.mp4')), 'duration/fps: run ../../checks.py')
    textured(w, gen)

def textured(w, gen):  # final stage: --textured adds shader-node surfaces; glTF export bakes them to images
    import time
    with tempfile.TemporaryDirectory() as td:
        out, glb = os.path.join(td, 't.blend'), os.path.join(td, 't.glb'); t0 = time.time()
        r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '-P', gen, '--', '--tiers', '5', '--seed', '1', '--out', out,
                            '--textured', '--glb', glb], capture_output=True, text=True, timeout=1800)
        dt = time.time() - t0
        check('final stage: --textured runs', r.returncode == 0 and os.path.exists(out), r.stderr[-300:] if r.returncode else f'{dt:.0f}s')
        if not os.path.exists(out): return
        bpy.ops.wm.open_mainfile(filepath=out); col = bpy.data.collections.get('Pagoda')
        mats = {s.material for o in (col.all_objects if col else []) for s in o.material_slots if s.material}
        tex_types = {'TEX_NOISE', 'TEX_VORONOI', 'TEX_WAVE', 'TEX_IMAGE', 'TEX_MUSGRAVE', 'TEX_BRICK', 'TEX_GRADIENT', 'TEX_MAGIC', 'TEX_CHECKER', 'TEX_GABOR'}
        textured_mats = [m for m in mats if m.use_nodes and any(n.type in tex_types for n in m.node_tree.nodes)]
        bump = [m for m in mats if m.use_nodes and any(n.type in ('BUMP', 'NORMAL_MAP', 'DISPLACEMENT') for n in m.node_tree.nodes)]
        emit = [m for m in mats if (b := bsdf(m)) and b.inputs['Emission Strength'].default_value > 0 and max(b.inputs['Emission Color'].default_value[:3]) > 0.05]
        check('final stage: >= 3 materials with texture nodes', len(textured_mats) >= 3, f'{len(textured_mats)} of {len(mats)}')
        check('final stage: surface relief (bump/normal/displacement) used', bool(bump), len(bump))
        check('final stage: an emissive material (lanterns)', bool(emit), len(emit))
        if os.path.exists(glb):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
            imgs = [i for i in bpy.data.images if i.size[0] >= 256]
            check('final stage: textured glb carries baked image textures (>= 256 px)', len(imgs) >= 1, [f'{i.name} {tuple(i.size)}' for i in imgs][:5])
        else: check('final stage: --glb with --textured writes a glb', False)
    plain = os.path.join(w, 'pagoda5_textured.blend'); check('pagoda5_textured.blend delivered', os.path.exists(plain))

FAULTS = ['camera clip_end', 'lantern hidden from render', 'missing wood texture', 'resolution 25%', 'sun energy 0', 'lantern emission 0']
def fault_state():
    O = bpy.data.objects; sc = bpy.context.scene; out = {}
    cam = sc.camera; tw = O.get('Tower')
    out['camera clip_end'] = bool(cam and tw and cam.data.clip_end > (cam.matrix_world.translation - tw.matrix_world.translation).length + 5)
    lan = O.get('Lantern'); out['lantern hidden from render'] = bool(lan and not lan.hide_render and lan.visible_get() is not None)
    missing = [im for im in bpy.data.images if im.source == 'FILE' and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath))
               and im.users > 0]
    out['missing wood texture'] = not missing and bpy.data.materials.get('Wood') is not None
    out['resolution 25%'] = (sc.render.resolution_x * sc.render.resolution_percentage // 100, sc.render.resolution_y * sc.render.resolution_percentage // 100) == (1920, 1080)
    sun = O.get('Sun') or next((o for o in O if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
    out['sun energy 0'] = bool(sun and sun.data.energy >= 0.5)
    pm = bpy.data.materials.get('LanternPaper'); b = bsdf(pm)
    emit = b and b.inputs['Emission Strength'].default_value > 0.5 and max(b.inputs['Emission Color'].default_value[:3]) > 0.1
    emit = emit or (pm and pm.use_nodes and any(n.type == 'EMISSION' and n.inputs['Strength'].default_value > 0.5 and n.outputs[0].is_linked for n in pm.node_tree.nodes))
    out['lantern emission 0'] = bool(emit)
    return out

def fix(w):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(w, 'broken.blend'))
    st = fault_state()
    # supplying the missing texture file is a valid fix, and it also makes broken.blend's path resolve; for "untouched",
    # check the planted reference is still there instead of whether the file is missing
    st['missing wood texture'] = not any(im.filepath == '//textures/wood_diffuse.png' for im in bpy.data.images)
    check('broken.blend left untouched (all 6 faults still there)', not any(st.values()), {k: v for k, v in st.items() if v})
    f = os.path.join(w, 'fixed.blend'); check('fixed.blend exists', os.path.exists(f))
    if not os.path.exists(f): return
    bpy.ops.wm.open_mainfile(filepath=f); st = fault_state()
    for k in FAULTS: check('fixed: ' + k, st[k])
    tw = bpy.data.objects.get('Tower')
    check('not remodelled (Tower dims, object count)', tw and close(tw.dimensions, (2.6, 2.6, 0.4), 0.03) and 10 <= len(bpy.data.objects) <= 14, len(bpy.data.objects))
    info = image_info(os.path.join(w, 'fixed.png'))
    check('fixed.png 1920x1080, no magenta', info and info['size'] == (1920, 1080) and info['magenta_share'] < 0.01, info)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; task, w = a[0], os.path.abspath(a[1])
    {'t1': t1, 't2': t2, 'fix': fix}[task](w)
    json.dump({'task': task, 'passed': sum(r['pass'] for r in R), 'total': len(R), 'checks': R}, open(os.path.join(w, 'blender_checks.json'), 'w'), indent=1)
    print(f"{sum(r['pass'] for r in R)}/{len(R)} passed")
