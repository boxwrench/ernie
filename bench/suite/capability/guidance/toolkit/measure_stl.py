#!/usr/bin/env python3
"""Measure STL files: bbox, size, volume, triangles, watertight, overhang share; optional ray probes.
  python3 measure_stl.py part.stl [more.stl ...] [--probe x,y,z dx,dy,dz]...
Pure numpy. Watertight = every edge shared by exactly two triangles. Overhang share = area of downward faces steeper than
45 degrees from vertical that are not on the bed, as a fraction of total area."""
import sys, struct, numpy as np

def load(path):
    data = open(path, 'rb').read()
    if data[:5].lower() == b'solid' and b'facet' in data[:400]:
        v = [list(map(float, l.split()[1:4])) for l in data.decode(errors='ignore').splitlines() if l.strip().startswith('vertex')]
        return np.array(v, dtype=np.float64).reshape(-1, 3, 3)
    n = struct.unpack('<I', data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return rec['v'].astype(np.float64).reshape(-1, 3, 3)

def stats(t):
    lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
    cr = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); area = np.linalg.norm(cr, axis=1) / 2
    vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    q = np.round(t / 1e-5).astype(np.int64).reshape(-1, 3)
    _, vid = np.unique(q, axis=0, return_inverse=True); vid = vid.reshape(-1, 3)
    e = np.sort(np.concatenate([vid[:, [0, 1]], vid[:, [1, 2]], vid[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    nz = cr[:, 2] / np.maximum(np.linalg.norm(cr, axis=1), 1e-12); cz = t[:, :, 2].mean(1)
    over = area[(nz < -np.cos(np.radians(45))) & (cz > lo[2] + 0.2)].sum() / max(area.sum(), 1e-12)
    return lo, hi, abs(vol), len(t), bool((cnt == 2).all()), int((cnt != 2).sum()), over

def probe(t, o, d):
    o, d = np.array(o, float), np.array(d, float); d /= np.linalg.norm(d)
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; p = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, p)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - t[:, 0]
    u = np.einsum('ij,ij->i', s, p) * inv; qv = np.cross(s, e1); v = (qv @ d) * inv; tt = np.einsum('ij,ij->i', e2, qv) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-9)
    return sorted(np.round(tt[hit], 4).tolist())

if __name__ == '__main__':
    args, probes = sys.argv[1:], []
    while '--probe' in args:
        i = args.index('--probe'); probes.append((list(map(float, args[i + 1].split(','))), list(map(float, args[i + 2].split(','))))); del args[i:i + 3]
    for f in args:
        t = load(f); lo, hi, vol, n, wt, bad, over = stats(t)
        print(f"{f}: bbox min {np.round(lo, 3).tolist()} max {np.round(hi, 3).tolist()} size {np.round(hi - lo, 3).tolist()}")
        print(f"  volume {vol:.2f}  triangles {n}  watertight {wt} (bad edges {bad})  overhang share {100 * over:.1f}%")
        for o, d in probes: print(f"  probe from {o} along {d}: hits at distances {probe(t, o, d) or 'none (clear)'}")
