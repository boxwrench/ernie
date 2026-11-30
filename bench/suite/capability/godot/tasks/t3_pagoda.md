Make an explorable 3D voxel pagoda in Godot 4 (GDScript) in `game/`.

- A first- or third-person walker on the grounds and up through the pagoda's tiers by stairs, ramps or ladders. Five or
  more tiers with architectural detail (eaves, brackets, railings, a finial), built from voxels (your own
  generator or a GridMap).
- A day–night cycle you can feel (sun, sky, lanterns that light up at dusk), plus a living environment (water, trees,
  particles, wildlife: your call).
- Reaching the top tier triggers an ending: a camera move, a title card, music or a sound if you add any.
- Test hook: an autoload `Game` with `func player() -> Node3D` and a signal `reached_top`, and a `Marker3D` named `Top`
  placed at the top trigger.
- It should hold 60 fps at 1920 × 1080 on this machine's integrated GPU. Say how you checked.

Check your work: capture frames headless (`--write-movie` exists) and look at them (vision tools are available), and
fix what doesn't read. Write `README.md`: controls, how it is built, what you checked, and an honest note on what didn't
work.
