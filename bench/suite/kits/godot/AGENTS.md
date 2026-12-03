# Godot kit
- `lib/`: GDScript helpers. `voxel.gd` (`VoxelBuilder`: box/cylinder/sphere/line, hidden-face culling,
  `to_mesh`), `kit.gd` (metres, camera fit, bbox/size, overlaps), `platformer.gd` (reference 2D controller).
  CC0 assets in `lib/assets`; `tools/fetch_libs.sh` re-downloads, `lib/VERSIONS.txt` has sha256 + licence.
- `template/`: a working pagoda scene (`main.tscn`) + hero part (`pagoda.gd`) + a 2D controller example
  (`player/Player.tscn`, `level.tscn`). Copy `lib/` and `template/` into your project, `lib/` at the root.
- Look at one model alone: `python3 tools/turntable.py scene.tscn --node Pagoda` -> 4 views + silhouette +
  real size in metres. 1 unit = 1 m. Auto-fit views hide scale errors, so always read the printed size.
- Render: `python3 tools/preview.py scene.tscn`, `tools/render.py scene.tscn --frames 24 --out clip.mp4`.
  Check headless: `python3 tools/inspect.py scene.tscn`; logic: `godot --headless --path . --script res://tests/check.gd`.
- CPU only: llvmpipe + gl_compatibility; tools refuse to render unless the renderer is llvmpipe. No GPU.
  Run renders in the foreground (backgrounded processes are killed); wait for >= 3 GB free.
