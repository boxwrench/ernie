# Blender kit
- `lib/kit.py`: CPU-only bpy helpers (metres, scene reset, ground/world/lights, camera aim, bbox report, camera paths). Import it in every script.
- `template/build_scene.py`: a working pagoda scene (hero part: `template/pagoda.py`). Build: `blender -b --factory-startup -P template/build_scene.py -- --outdir .`
- Look at one part alone: `python3 tools/turntable.py scene.blend --collection Pagoda` -> 5 views (4 + silhouette) and its real size in metres. 1 unit = 1 m, Z up.
- Render: `python3 tools/render.py scene.blend --out shot.mp4` (Cycles CPU; run `--estimate` first). Check a saved scene: `blender -b scene.blend -P tools/inspect.py`.
- CPU only: Cycles device='CPU' or Workbench. Never EEVEE/OptiX/HIP. No GPU. Run renders in the foreground.
- CC0 assets in `lib/assets` (dawn HDRI, wood/roof/stone 1k); `tools/fetch_libs.sh` re-downloads, `lib/VERSIONS.txt` has sha256.
