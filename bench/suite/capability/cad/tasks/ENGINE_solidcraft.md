Engine for this task: **SolidCraft** (open-source parametric B-rep CAD), not OpenSCAD.

- Use the `solidcraft` MCP tools: `find_commands` / `call_command` / `batch` to model, `inspect_design` to read the
  timeline and parameters, `measure` and `body_topology` to check dimensions, and `skill_reference` for SolidCraft's own
  modelling guides. The server runs on a separate machine. Files you save or export land in its working folder, and
  `./sync_solidcraft.sh` copies them into `./solidcraft_out/` here.
- Wherever the task asks for a `.scad` file, deliver a SolidCraft design (`.sc`) instead, with the same named parameters as
  SolidCraft user parameters. Export the meshes (STL) and, for single parts, a STEP file. Sync them and copy the
  deliverables into this folder under the names the task gives.
- For the enclosure: `board_length`, `board_width` and `component_height` must be user parameters that drive the whole
  design. The grader re-exports your `enclosure.sc` with other values (`solidcraft-cli run --in enclosure.sc --param ...`).
  The exported assembly is every body in the design.
