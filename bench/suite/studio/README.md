# Film studio

A folder that gives a model a head start on short voxel films in three.js: notes (`AGENTS.md`), pinned libraries
(`lib/`: three.js 0.170 + add-ons, GSAP 3.12, `voxel.js`, `fx.js`), CPU-only tools (`tools/preview.py`,
`tools/turntable.py` for one hero from four sides plus a silhouette, `tools/render_film.py` with a `--proxy` quick
cut), a 5 s starter film (`template/film.html`) and an example hero module (`template/heroes/turtle.js`).

- Watch the template live: `python3 -m http.server` here, then open `template/film.html?play` (or `?orbit`).
- Render it: `cd template && python3 ../tools/render_film.py film.html --force` (without `--force` the full
  render waits for three `Pass N:` lines in a PLAN.md next to the film; `--proxy` never does).
- Tests: `tests/test_tools.sh` and `tests/test_v2.sh` (tools), `tools/selftest.py` (voxel and particle helpers).
- Re-download the libraries: `tools/fetch_libs.sh` (versions and checksums in `lib/VERSIONS.txt`).

Rendering uses headless Chrome with SwiftShader (software WebGL) so the GPU stays free for the model server.
