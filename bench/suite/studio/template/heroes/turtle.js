// Worked example of a hero module: a sea turtle carved from drawn outlines, with moving parts.
// Check it alone:  python3 tools/turntable.py template/heroes/turtle.js   (views, silhouette, size, motion strip)
// Use it in a film: import { build } from './heroes/turtle.js'; const turtle = build(); scene.add(turtle);
//                   and in __seek(t): turtle.userData.pose(t);
// Big forms first (the outlines), then medium (flippers on their own pivots), then small (eyes, shell pattern).
import * as THREE from 'three';
import { VoxelModel, fromProfiles, PALETTE, vary } from 'studio/voxel.js';   // the import map points studio/ at lib/, wherever this file lives

const C = { S: 0x4d6b3c, B: 0xc9b98a, H: 0x7d8f5a };

// A part that moves is its own model inside a pivot Group placed at the joint; rotate the pivot.
function limb(length, color, side) {
  const m = new VoxelModel(1);
  m.line([0, 0, 0], [side * length, -1, 2], color, 0); m.line([0, 0, -1], [side * length, -1, 1], color, 0);
  const pivot = new THREE.Group(); pivot.add(m.toMesh()); return pivot;
}

export function build() {
  const body = fromProfiles({
    // side: head on the right faces +z; S shell, B belly, H head
    side: [
      '....SSSSSS......',
      '..SSSSSSSSSS....',
      '.SSSSSSSSSSSS.HH',
      'SSSSSSSSSSSSSHHH',
      'BBBBBBBBBBBBBHH.',
      '.BBBBBBBBBBB....',
    ],
    front: [
      '....SSSSSS....',
      '..SSSSSSSSSS..',
      '.SSSSSSSSSSSS.',
      'SSSSSSSSSSSSSS',
      'BBBBBBBBBBBBBB',
      '.BBBBBBBBBBBB.',
    ],
    // top: rows run front-to-back along z (first row = tail end), keeps the head narrow
    top: [
      '....######....', '..##########..', '.############.', '##############', '##############',
      '##############', '##############', '##############', '##############', '##############',
      '.############.', '..##########..', '...########...', '.....####.....', '.....####.....', '......##......',
    ],
    colors: C, size: 1,
  });
  body.forEach((x, y, z, c) => { if (c === C.S && (x + z) % 4 === 0) body.set(x, y, z, vary(0x3a5530, x, y, z, 0.1)); });  // shell pattern
  for (const sx of [-1, 1]) body.set(sx, 3, 7, PALETTE.charcoal);                                                       // eyes
  const turtle = new THREE.Group(); turtle.add(body.toMesh());
  const flippers = [];
  for (const [sx, z, len] of [[-1, 3, 6], [1, 3, 6], [-1, -5, 3], [1, -5, 3]]) {
    const f = limb(len, C.H, sx); f.position.set(sx * 6, 2, z); turtle.add(f); flippers.push(f);
  }
  // pose(t): every moving part is a pure function of t. Front flippers sweep in a slow stroke, back ones steer.
  turtle.userData.pose = t => {
    const stroke = Math.sin(t * 2.2);
    flippers.forEach((f, i) => { const front = i < 2, sx = i % 2 ? 1 : -1;
      f.rotation.z = sx * (front ? 0.5 * stroke : 0.2 * Math.sin(t * 2.2 + 1));
      f.rotation.y = sx * (front ? 0.35 * Math.cos(t * 2.2) : 0); });
    turtle.children[0].position.y = 0.3 * Math.sin(t * 2.2 + 0.6);                              // body rises with each stroke
  };
  turtle.userData.pose(0);
  return turtle;
}
