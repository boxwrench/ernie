// A test hero for turntable.py: a 6x6x6 voxel cube.
import { VoxelModel } from '../lib/voxel.js';
export function build() { return new VoxelModel(1).box(-3, 0, -3, 2, 5, 2, 0x88aa44).toMesh(); }
