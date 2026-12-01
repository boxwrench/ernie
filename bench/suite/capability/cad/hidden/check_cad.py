#!/usr/bin/env python3
"""CAD grader. Run after the arm ends, from outside the work dir:

  python3 check_cad.py bracket   <workdir>
  python3 check_cad.py enclosure <workdir>      # also re-renders enclosure.scad at a second board size
  python3 check_cad.py pagoda    <workdir>

Prints one line per check and writes <workdir>/cad_checks.json. Needs trimesh + numpy (+ rtree for ray tests) and
openscad on PATH for the parametric re-render.
"""
import glob, json, math, os, re, subprocess, sys, tempfile
import numpy as np, trimesh

R = []
def check(name, ok, detail=''):
    R.append({'check': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, detail)

def load(path):
    m = trimesh.load(path, force='mesh'); m.merge_vertices(); return m

def ray_hits(m, origin, direction, tmax):
    locs, _, _ = m.ray.intersects_location([origin], [direction])
    d = [np.dot(l - origin, direction) for l in locs]
    return sorted(x for x in d if 1e-6 < x < tmax)

def overhang_fraction(m, angle=45.0):
    n, a = m.face_normals, m.area_faces
    zmin = m.bounds[0][2]; cz = m.triangles_center[:, 2]
    down = (n[:, 2] < -math.cos(math.radians(angle))) & (cz > zmin + 0.2)  # downward faces not on the bed
    return float(a[down].sum() / a.sum())

def bracket(w):
    m = load(os.path.join(w, 'bracket.stl'))
    check('watertight', m.is_watertight)
    ext = m.bounds[1] - m.bounds[0]
    check('bbox 40x20x30 ±0.1', np.allclose(ext, [40, 20, 30], atol=0.1), str(np.round(ext, 3)))
    ref = 40*20*5 + 5*20*30 - 5*20*5 + (9 - math.pi*9/4)*20 - 2*math.pi*2.2**2*5
    check('volume ±1.5%% of %.1f' % ref, abs(m.volume - ref) / ref < 0.015, '%.1f' % m.volume)
    o = m.bounds[0]  # tolerate a model that left the origin elsewhere: probe relative to min corner
    check('base hole through', not ray_hits(m, o + [28, 10, -1], np.array([0, 0, 1.]), 7), '')
    check('upright hole through', not ray_hits(m, o + [-1, 10, 20], np.array([1, 0, 0.]), 7), '')
    check('inside fillet present', m.contains([o + [5.4, 10, 5.4]])[0], 'material at (5.4,10,5.4)')
    check('no material past fillet', not m.contains([o + [7.5, 10, 7.5]])[0], 'empty at (7.5,10,7.5)')

def envelope_checks(asm, L, W, H, sh, tag):
    pts = []  # board + component envelope, shrunk 0.05, skipping the 4 screw columns
    for x in np.linspace(0.05, L - 0.05, 25):
        for y in np.linspace(0.05, W - 0.05, 17):
            if min(math.hypot(x - hx, y - hy) for hx in (3.5, L - 3.5) for hy in (3.5, W - 3.5)) < 2.5: continue
            for z in np.linspace(sh + 0.05, sh + 1.6 + H - 0.05, 8): pts.append([x, y, z])
    inside = asm.contains(np.array(pts)).sum()
    check(f'{tag}: board+components clear of the parts', inside == 0, f'{inside}/{len(pts)} envelope points inside material')
    z0 = sh + 3.2; hit = []
    for dy, dz in ((0, 0), (5.9, 3.2), (-5.9, 3.2), (5.9, -3.2), (-5.9, -3.2)):
        hit += ray_hits(asm, np.array([-25, W / 2 + dy, z0 + dz]), np.array([1, 0, 0.]), 25.5)
    check(f'{tag}: USB-C opening clear for 12.5x7 overmould', not hit, f'{len(hit)} wall hits')
    for name, o, d in (('right wall', [L + 0.31, W / 2, sh + 5], [1, 0, 0]), ('front wall', [L / 2, -0.31, sh + 5], [0, -1, 0]),
                       ('back wall', [L / 2, W + 0.31, sh + 5], [0, 1, 0])):
        h = ray_hits(asm, np.array(o) - 0.3 * np.array(d), np.array(d, float), 30)
        t = (h[1] - h[0]) if len(h) >= 2 else 0
        check(f'{tag}: {name} >= 1.9 mm', t >= 1.9, '%.2f mm' % t)

def enclosure(w):
    parts = {p: os.path.join(w, p + '.stl') for p in ('base', 'lid', 'assembly')}
    for p, f in parts.items():
        ok = os.path.exists(f); check(f'{p}.stl exists', ok)
        if ok and p != 'assembly':
            m = load(f); check(f'{p} watertight', m.is_watertight)
            of = overhang_fraction(m); check(f'{p} support-free (overhang area <= 2%)', of <= 0.02, '%.1f%%' % (100 * of))
    txt = open(os.path.join(w, 'README.md')).read() if os.path.exists(os.path.join(w, 'README.md')) else ''
    mm = re.search(r'standoff_height:\s*([\d.]+)', txt); check('README standoff_height line', mm)
    if not (mm and os.path.exists(parts['assembly'])): return
    sh = float(mm.group(1)); envelope_checks(load(parts['assembly']), 60, 40, 12, sh, 'given board')
    scad, sc = os.path.join(w, 'enclosure.scad'), os.path.join(w, 'enclosure.sc')
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, 'asm2.stl')
        if os.path.exists(sc):  # SolidCraft arm: re-export on the tool box with new parameter values
            host = os.environ.get('SC_HOST', 'nautilus'); rd = 'bench-sc-grade-%d' % os.getpid()
            subprocess.run(['ssh', '-o', 'BatchMode=yes', host, f'mkdir -p ~/{rd}'], check=True)
            subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', sc, f'{host}:{rd}/enclosure.sc'], check=True)
            r = subprocess.run(['ssh', '-o', 'BatchMode=yes', host, f'cd ~/{rd} && ~/.local/bin/solidcraft-cli run --in enclosure.sc '
                                '--param board_length=85 --param board_width=52 --param component_height=18 --out asm2.stl'],
                               capture_output=True, text=True, timeout=1800)
            subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', f'{host}:{rd}/asm2.stl', out])
            subprocess.run(['ssh', '-o', 'BatchMode=yes', host, f'rm -rf ~/{rd}'])
        else:
            r = subprocess.run(['openscad', '-o', out, '-D', 'board_length=85', '-D', 'board_width=52', '-D', 'component_height=18',
                                '-D', 'part="assembly"', scad], capture_output=True, text=True, timeout=1800)
        check('re-render at 85x52, components 18', r.returncode == 0 and os.path.exists(out), r.stderr[-200:] if r.returncode else '')
        if os.path.exists(out): envelope_checks(load(out), 85, 52, 18, sh, 'resized board')

def pagoda(w):
    allstl = [f for f in glob.glob(os.path.join(w, '**', '*.stl'), recursive=True)
              if '/toolkit/' not in f and '/tmp/' not in f and '/solidcraft_out/' not in f]  # the brief doesn't fix a folder
    asm = [f for f in allstl if os.path.basename(f) == 'assembly.stl']
    stls = [f for f in allstl if os.path.basename(f) != 'assembly.stl']
    check('at least 5 part STLs', len(stls) >= 5, str(len(stls)))
    for f in sorted(stls):
        m = load(f); n = os.path.basename(f); ext = m.bounds[1] - m.bounds[0]
        check(f'{n} watertight', m.is_watertight)
        check(f'{n} fits 180x180 bed', ext[0] <= 180 and ext[1] <= 180, str(np.round(ext, 1)))
        of = overhang_fraction(m); check(f'{n} support-free (overhang area <= 3%)', of <= 0.03, '%.1f%%' % (100 * of))
    a = asm[0] if asm else os.path.join(w, 'assembly.stl')
    if os.path.exists(a):
        ext = load(a).extents
        check('assembled height <= 120', ext[2] <= 120.05, '%.1f' % ext[2])
        check('footprint <= 80x80', ext[0] <= 80.05 and ext[1] <= 80.05, str(np.round(ext[:2], 1)))
    else: check('assembly.stl exists', False)
    print('thin features (< 0.8 mm) and keying: check by eye in a slicer; record in the review')

if __name__ == '__main__':
    task, w = sys.argv[1], os.path.abspath(sys.argv[2])
    {'bracket': bracket, 'enclosure': enclosure, 'pagoda': pagoda}[task](w)
    json.dump({'task': task, 'passed': sum(r['pass'] for r in R), 'total': len(R), 'checks': R},
              open(os.path.join(w, 'cad_checks.json'), 'w'), indent=1)
    print(f"{sum(r['pass'] for r in R)}/{len(R)} passed")
