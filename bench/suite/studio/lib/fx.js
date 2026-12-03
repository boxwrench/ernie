// fx.js — particles that are a pure function of time, so any frame renders the same when you seek to it.
//
//   import { particles, presets } from './lib/fx.js';
//   const fire = particles(presets.embers({ count: 800, origin: [0, 2, 0], spread: 3 }));
//   scene.add(fire.points);
//   // in __seek(t):  fire.update(t);
//
// A config is { count, seed, spawn(i, rand) -> particle, gravity:[x,y,z], drag, blending, sizeScale }.
// A particle is { p0:[x,y,z], v:[x,y,z], born, life, color, size, period? }: it exists from `born` for `life`
// seconds; with `period` it re-emits every `period` seconds (continuous emitters). Write your own spawn for
// anything the presets don't cover (atomic breath, wing gusts, debris): it is called once per particle at creation.
import * as THREE from 'three';

export function rng(seed = 1) {   // mulberry32: deterministic random numbers in [0, 1)
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const VERT = `attribute float size; attribute float alpha; attribute vec3 color; varying float vA; varying vec3 vC; uniform float scale;
void main(){ vA = alpha; vC = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = size * scale / -mv.z; gl_Position = projectionMatrix * mv; }`;
const FRAG = `varying float vA; varying vec3 vC;
void main(){ vec2 d = gl_PointCoord - 0.5; float r = dot(d, d); if (r > 0.25) discard; gl_FragColor = vec4(vC, vA * (1.0 - r * 4.0)); }`;

export function particles({ count = 500, seed = 1, spawn, gravity = [0, -9.8, 0], drag = 0, blending = THREE.AdditiveBlending, sizeScale = 300 }) {
  const rand = rng(seed), P = [];
  for (let i = 0; i < count; i++) P.push(spawn(i, rand));
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(count * 3), col = new Float32Array(count * 3), size = new Float32Array(count), alpha = new Float32Array(count);
  const c = new THREE.Color();
  P.forEach((p, i) => { c.set(p.color ?? 0xffffff); col.set([c.r, c.g, c.b], 3 * i); size[i] = p.size ?? 1; });
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setAttribute('size', new THREE.BufferAttribute(size, 1)); geo.setAttribute('alpha', new THREE.BufferAttribute(alpha, 1));
  const mat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { scale: { value: sizeScale } },
    transparent: true, depthWrite: false, blending });
  const points = new THREE.Points(geo, mat); points.frustumCulled = false;
  function update(t) {
    for (let i = 0; i < count; i++) {
      const p = P[i]; let age = t - p.born;
      if (p.period && age >= 0) age %= p.period;
      if (age < 0 || age > p.life) { alpha[i] = 0; pos[3 * i] = pos[3 * i + 1] = pos[3 * i + 2] = 0; continue; }
      const k = drag > 0 ? (1 - Math.exp(-drag * age)) / drag : age;   // distance factor with linear drag
      for (let a = 0; a < 3; a++) pos[3 * i + a] = p.p0[a] + p.v[a] * k + 0.5 * gravity[a] * age * age;
      alpha[i] = Math.sin(Math.PI * (age / p.life)) * (p.alpha ?? 1);
    }
    geo.attributes.position.needsUpdate = true; geo.attributes.alpha.needsUpdate = true;
  }
  update(0);
  return { points, update, particles: P };
}

const pick = (r, colors) => colors[Math.floor(r() * colors.length)];
const around = (r, o, s) => [o[0] + (r() - 0.5) * 2 * s, o[1], o[2] + (r() - 0.5) * 2 * s];

// Presets return a config for particles(). Common options: count, seed, origin [x,y,z], spread, start, end.
export const presets = {
  // Rising sparks from a fire or burning ground; continuous.
  embers: ({ count = 600, seed = 1, origin = [0, 0, 0], spread = 2, start = 0, size = 0.6, colors = [0xffb347, 0xff6a1a, 0xffe08a] } = {}) => ({
    count, seed, gravity: [0, 1.5, 0], drag: 0.6,
    spawn: (i, r) => ({ p0: around(r, origin, spread), v: [(r() - 0.5) * 2, 1 + r() * 3, (r() - 0.5) * 2],
      born: start + r() * 3, life: 1.5 + r() * 2, period: 3.5, color: pick(r, colors), size: size * (0.5 + r()) }) }),
  // One burst of fast sparks at time `at` (impacts, clashes, lightning strikes).
  sparks: ({ count = 400, seed = 2, origin = [0, 0, 0], at = 1, speed = 12, size = 0.5, colors = [0xffffff, 0xfff1a8, 0xffb347] } = {}) => ({
    count, seed, gravity: [0, -9.8, 0], drag: 1.2,
    spawn: (i, r) => { const th = r() * Math.PI * 2, ph = Math.acos(2 * r() - 1), s = speed * (0.4 + r());
      return { p0: [...origin], v: [s * Math.sin(ph) * Math.cos(th), s * Math.cos(ph), s * Math.sin(ph) * Math.sin(th)],
        born: at + r() * 0.05, life: 0.5 + r() * 0.9, color: pick(r, colors), size: size * (0.5 + r()) }; } }),
  // Glittering scales / dust drifting down from wings over an area; continuous.
  scales: ({ count = 800, seed = 3, origin = [0, 10, 0], spread = 8, start = 0, size = 0.5, colors = [0xffd27a, 0xfff4c2, 0x9fe8ff, 0xd98a2b] } = {}) => ({
    count, seed, gravity: [0, -0.6, 0], drag: 0.4,
    spawn: (i, r) => ({ p0: [origin[0] + (r() - 0.5) * 2 * spread, origin[1] + (r() - 0.5) * 2, origin[2] + (r() - 0.5) * 2 * spread],
      v: [(r() - 0.5) * 1.5, -r(), (r() - 0.5) * 1.5], born: start + r() * 4, life: 3 + r() * 3, period: 6,
      color: pick(r, colors), size: size * (0.4 + r()) }) }),
  // Falling rain over an area; continuous. Use NormalBlending-ish colours (pale blue-grey).
  rain: ({ count = 2000, seed = 4, origin = [0, 30, 0], spread = 40, start = 0, size = 0.25, colors = [0xaabbcc, 0xcfd8e3] } = {}) => ({
    count, seed, gravity: [0, -30, 0], drag: 0,
    spawn: (i, r) => ({ p0: [origin[0] + (r() - 0.5) * 2 * spread, origin[1] + r() * 5, origin[2] + (r() - 0.5) * 2 * spread],
      v: [1.5, -10, 0], born: start + r() * 1.2, life: 1.2, period: 1.2, color: pick(r, colors), size, alpha: 0.6 }) }),
  // A burst of water spray thrown up at time `at` (a footstep in the sea, a body crashing down).
  spray: ({ count = 700, seed = 5, origin = [0, 0, 0], at = 1, spread = 3, speed = 9, size = 0.7, colors = [0xffffff, 0xd8eef7, 0xa9d6e8] } = {}) => ({
    count, seed, gravity: [0, -9.8, 0], drag: 0.3, blending: THREE.NormalBlending,
    spawn: (i, r) => ({ p0: around(r, origin, spread), v: [(r() - 0.5) * speed * 0.6, speed * (0.5 + r()), (r() - 0.5) * speed * 0.6],
      born: at + r() * 0.3, life: 1.2 + r() * 1.3, color: pick(r, colors), size: size * (0.5 + r()), alpha: 0.85 }) }),
};
