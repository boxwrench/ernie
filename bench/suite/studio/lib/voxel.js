// voxel.js — build voxel models with shape helpers, render them as a few InstancedMeshes.
//
//   import { VoxelModel, PALETTE, vary } from './lib/voxel.js';
//   const m = new VoxelModel(0.5);                 // voxel edge length in world units
//   m.box(-4, 0, -4, 4, 1, 4, PALETTE.stone);      // inclusive integer corners
//   m.cylinder(0, 2, 0, 3, 6, PALETTE.redLacquer, { hollow: true });
//   m.set(0, 9, 0, PALETTE.lantern);
//   scene.add(m.toMesh({ emissive: new Map([[PALETTE.lantern, 4]]) }));
//
// Coordinates are integers in [-511, 511]. Later calls overwrite earlier voxels. Voxels hidden on all six sides are
// not drawn. Each emissive colour gets its own glowing material (pair it with bloom); everything else shares one
// material with a colour per instance. For an animated part (a wing, a tail, a jaw), build it as its own model and
// move the returned Group.
import * as THREE from 'three';

const OFF = 512, SPAN = 1024;
const key = (x, y, z) => ((x + OFF) * SPAN + (y + OFF)) * SPAN + (z + OFF);
const unkey = k => { const z = k % SPAN, r = (k - z) / SPAN, y = r % SPAN, x = (r - y) / SPAN; return [x - OFF, y - OFF, z - OFF]; };

export const PALETTE = {
  stone: 0x8a8577, darkStone: 0x4f4c45, moss: 0x5d7a3a, grass: 0x6f9a3f, sand: 0xd8c690, dirt: 0x6b4f35,
  water: 0x2a6f97, deepWater: 0x123c5a, snow: 0xf2f4f7, wood: 0x7a4b2a, darkWood: 0x3e2617,
  redLacquer: 0xb3261e, vermilion: 0xd9461f, gold: 0xe0b33a, jade: 0x3fa37a, tealTile: 0x2f6f6a, roofTile: 0x2b3440,
  white: 0xf0ede4, ivory: 0xe8dcc0, lantern: 0xffb347, fire: 0xff6a1a, ember: 0xffcf5a, glow: 0x9fe8ff,
  scaleGreen: 0x3b4a3a, charcoal: 0x26282b, bone: 0xd9d2bf, atomicBlue: 0x5fd0ff, mothWing: 0xd98a2b, mothDark: 0x5a2d12,
};

// Carve a shape from drawn outlines (a visual hull): a voxel exists where the side, front (and optional top)
// outlines all overlap. Draw each view as rows of text, top row first; '.' or ' ' is empty, any other character is
// filled and picks a colour from `colors` (the side view's character wins, then the front's).
//   side:  columns run along z, from -z (left) to +z (right): put the head on the right to face +z.
//   front: columns run along x, from -x (left) to +x (right). Same number of rows as the side view.
//   top:   rows run along z (first row = -z), columns along x. Optional; use it for tails, wings, snouts.
// The bottom row sits at y = 0; x and z are centred. `at` moves the result. Returns a VoxelModel you can keep
// adding to (eyes, spines, glowing details) before calling toMesh().
//   const lizard = fromProfiles({ side: [...], front: [...], colors: { G: PALETTE.scaleGreen, S: PALETTE.bone } });
export function fromProfiles({ side, front, top = null, colors = {}, size = 0.5, at = [0, 0, 0] }) {
  if (side.length !== front.length) throw new Error(`fromProfiles: side has ${side.length} rows, front has ${front.length}`);
  const filled = ch => ch !== undefined && ch !== '.' && ch !== ' ';
  const H = side.length, D = Math.max(...side.map(r => r.length)), W = Math.max(...front.map(r => r.length));
  const z0 = Math.floor(D / 2), x0 = Math.floor(W / 2), m = new VoxelModel(size);
  for (let r = 0; r < H; r++) for (let c = 0; c < D; c++) {
    const sc = side[r][c]; if (!filled(sc)) continue;
    for (let k = 0; k < W; k++) {
      const fc = front[r][k]; if (!filled(fc)) continue;
      if (top && !filled((top[c] ?? '')[k])) continue;
      m.set(at[0] + k - x0, at[1] + H - 1 - r, at[2] + c - z0, colors[sc] ?? colors[fc] ?? 0x888888);
    }
  }
  return m;
}

// Deterministic colour variation: the same voxel always gets the same shade (good for stone, scales, tiles).
export function vary(color, x, y, z, amount = 0.08) {
  let h = (x * 374761393 + y * 668265263 + z * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177; h ^= h >>> 16;
  const f = 1 + amount * (((h >>> 0) % 1000) / 500 - 1);
  const c = new THREE.Color(color); c.r = Math.min(1, c.r * f); c.g = Math.min(1, c.g * f); c.b = Math.min(1, c.b * f);
  return c.getHex();
}

export class VoxelModel {
  constructor(size = 1) {   // size = edge length of ONE voxel in world units (0.5 is typical), not the grid size
    if (!(size > 0 && size <= 4)) throw new Error(`VoxelModel(${size}): size is the edge length of one voxel in world units ` +
      `(try 0.5), not the size of the grid; coordinates are unbounded integers in [-511, 511]`);
    this.size = size; this.v = new Map(); }
  get count() { return this.v.size; }

  set(x, y, z, color) { this.v.set(key(Math.round(x), Math.round(y), Math.round(z)), color); return this; }
  remove(x, y, z) { this.v.delete(key(Math.round(x), Math.round(y), Math.round(z))); return this; }
  has(x, y, z) { return this.v.has(key(Math.round(x), Math.round(y), Math.round(z))); }

  box(x0, y0, z0, x1, y1, z1, color) {
    for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
      for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
        for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) this.set(x, y, z, color);
    return this;
  }
  carve(x0, y0, z0, x1, y1, z1) {   // remove every voxel in the box (windows, doors, arches)
    for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
      for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
        for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) this.remove(x, y, z);
    return this;
  }
  // Vertical cylinder: base centre (cx, cy, cz), radius r, height h (y from cy to cy+h-1).
  cylinder(cx, cy, cz, r, h, color, { hollow = false } = {}) {
    const R = Math.ceil(r);
    for (let y = cy; y < cy + h; y++) for (let dx = -R; dx <= R; dx++) for (let dz = -R; dz <= R; dz++) {
      const d2 = dx * dx + dz * dz;
      if (d2 <= r * r && (!hollow || d2 > (r - 1) * (r - 1))) this.set(cx + dx, y, cz + dz, color);
    }
    return this;
  }
  // Vertical cone: base radius r at cy, narrowing to a point at cy+h-1.
  cone(cx, cy, cz, r, h, color) {
    for (let i = 0; i < h; i++) { const ri = r * (1 - i / Math.max(1, h - 1)); this.cylinder(cx, cy + i, cz, Math.max(ri, 0.5), 1, color); }
    return this;
  }
  sphere(cx, cy, cz, r, color, { sy = 1 } = {}) {   // sy squashes or stretches vertically (ellipsoid)
    const R = Math.ceil(r), RY = Math.ceil(r * sy);
    for (let dx = -R; dx <= R; dx++) for (let dy = -RY; dy <= RY; dy++) for (let dz = -R; dz <= R; dz++)
      if (dx * dx + (dy / sy) * (dy / sy) + dz * dz <= r * r) this.set(cx + dx, cy + dy, cz + dz, color);
    return this;
  }
  line(a, b, color, thickness = 0) {   // a, b: [x, y, z]; thickness adds a cube of that radius at each step
    const n = Math.max(1, Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]), Math.abs(b[2] - a[2]));
    for (let i = 0; i <= n; i++) {
      const x = Math.round(a[0] + (b[0] - a[0]) * i / n), y = Math.round(a[1] + (b[1] - a[1]) * i / n), z = Math.round(a[2] + (b[2] - a[2]) * i / n);
      if (thickness > 0) this.box(x - thickness, y - thickness, z - thickness, x + thickness, y + thickness, z + thickness, color);
      else this.set(x, y, z, color);
    }
    return this;
  }
  mirrorX(cx = 0) { for (const [k, c] of [...this.v]) { const [x, y, z] = unkey(k); this.set(2 * cx - x, y, z, c); } return this; }
  mirrorZ(cz = 0) { for (const [k, c] of [...this.v]) { const [x, y, z] = unkey(k); this.set(x, y, 2 * cz - z, c); } return this; }
  // Repeat the current voxels n times around the vertical axis through (cx, cz) — for 4- or 8-fold buildings.
  rotateCopies(n, cx = 0, cz = 0) {
    const src = [...this.v];
    for (let i = 1; i < n; i++) { const a = (2 * Math.PI * i) / n, ca = Math.cos(a), sa = Math.sin(a);
      for (const [k, c] of src) { const [x, y, z] = unkey(k); const dx = x - cx, dz = z - cz;
        this.set(cx + dx * ca - dz * sa, y, cz + dx * sa + dz * ca, c); } }
    return this;
  }
  forEach(fn) { for (const [k, c] of this.v) { const [x, y, z] = unkey(k); fn(x, y, z, c); } }

  toMesh({ emissive = new Map(), roughness = 0.85, metalness = 0.0, castShadow = true, receiveShadow = true } = {}) {
    const s = this.size, geo = new THREE.BoxGeometry(s, s, s), groups = new Map();
    const N = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
    for (const [k, c] of this.v) {
      const [x, y, z] = unkey(k);
      if (N.every(([a, b, d]) => this.v.has(key(x + a, y + b, z + d)))) continue;   // fully hidden
      const g = emissive.has(c) ? c : 'solid';
      if (!groups.has(g)) groups.set(g, []);
      groups.get(g).push(x, y, z, c);
    }
    const out = new THREE.Group(), m4 = new THREE.Matrix4(), col = new THREE.Color();
    for (const [g, arr] of groups) {
      const n = arr.length / 4;
      const mat = g === 'solid' ? new THREE.MeshStandardMaterial({ roughness, metalness })
        : new THREE.MeshStandardMaterial({ color: g, emissive: g, emissiveIntensity: emissive.get(g), roughness: 0.5 });
      const mesh = new THREE.InstancedMesh(geo, mat, n);
      for (let i = 0; i < n; i++) {
        m4.makeTranslation(arr[4 * i] * s, arr[4 * i + 1] * s, arr[4 * i + 2] * s); mesh.setMatrixAt(i, m4);
        if (g === 'solid') mesh.setColorAt(i, col.setHex(arr[4 * i + 3]));
      }
      mesh.castShadow = castShadow && g === 'solid'; mesh.receiveShadow = receiveShadow;
      out.add(mesh);
    }
    return out;
  }
}
