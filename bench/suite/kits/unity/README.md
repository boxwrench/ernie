# Unity kit (ERNIE)

Unity 6.3 LTS (6000.3.30f1), driven by ERNIE over MCP. The run script (`data/run/studio/run_studio.sh` with
`KIT=bench/suite/kits/unity`) creates a fresh project in the isolated run dir, copies `template/Kit` into
`project/Assets/`, opens the editor with graphics pinned to the RX 7900 XT eGPU (`tools/unity-egpu`, outside dsh's
sandbox), waits until it answers, and adds `tools/unity-mcp` (13 grouped tools, ~5K tokens) to that run's dsh patch.
After the run it closes the editor and copies the project out without `Library/`, `Temp/`, `obj/`, `Logs/`.

- `AGENTS.md`: what ERNIE reads (7 lines).
- `template/Kit/Editor/Kit.cs`: materials, primitives in metres, `Size`, `Turntable` (4 views + silhouette + real size),
  `Check` (cameras, lights, pink materials, objects below ground), `Save`, `NewScene`.
- `template/Kit/Editor/Example.cs`: a working pagoda scene. `template/Kit/Runtime/WalkCamera.cs`: WASD walk camera.
- `tests/run.sh`: end to end on a throwaway project (~3 min, 9 checks).

Why MCP and not the CLI: dsh's sandbox has its own PID namespace, so `unity command` inside it cannot find the editor.
MCP servers are started by dsh itself, outside the sandbox. Gotchas: arguments are hyphenated (`output-path`); C# eval is
the separate `script_eval` tool; the editor needs ~1 min after the compile reports done before it answers.
