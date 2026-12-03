# Film studio
- `template/film.html`: a working voxel film (sky, sea, island, tower, particles, GSAP timeline, shot list, bloom).
  Copy it to `film.html`. Helpers: `lib/voxel.js` (shapes, `fromProfiles`, palette), `lib/fx.js` (particles).
- Put each hero in `heroes/x.js` (example: `template/heroes/turtle.js`) and check it with `tools/turntable.py heroes/x.js`:
  four views, a silhouette, and its real size. 1 world unit = 1 m.
- `tools/preview.py film.html` (contact sheet), `tools/render_film.py film.html --proxy` (quick cut). The full
  render needs three `Pass N: what you fixed` lines in PLAN.md, one per proxy-and-fix round.
- CPU only (no GPU browser, no WebGPU). Every frame is a pure function of `t`. Run renders in the foreground.
- Keep the sun out of the lens and check bloom/fog at the climax: glare washes whole shots out.
