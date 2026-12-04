# Unity kit
- Unity 6.3 is already open on `project/`. Drive it with the `unity` MCP tools; most take `command` plus `args` (parameter names as listed, e.g. `output-path`).
- Build in C#: `script_eval` with `{"code": "..."}` runs C# in the editor and returns its value. Helpers in `project/Assets/Kit/Editor/Kit.cs`: `Kit.Mat`, `Box`, `Cylinder`, `Sphere`, `Group`, `NewScene`, `Save`. For a big build write a static class in `project/Assets/Editor/`, then `script` `recompile`, then eval `return MyBuild.Build();`.
- Working example: `project/Assets/Kit/Editor/Example.cs` (eval `return Example.Build();`). Copy it to start.
- One model alone: eval `return Kit.Turntable("Pagoda");` -> `project/Captures/turntable.png` (4 views + silhouette) and its real size. 1 unit = 1 m, Y up. Read the size every time.
- The shot: `capture` `game_view` with `{"output-path": "Captures/shot.png"}` (also `scene_view`). After every change: eval `return Kit.Check();` and `console` `get` with `{"level": "error"}`.
- Save with `Kit.Save()`; unsaved work is lost when the editor closes. `project/Assets/Kit/Runtime/WalkCamera.cs` is a WASD walk camera for explorable scenes; `editor_playmode` enters Play mode.
- After a recompile the editor reloads for ~10-30 s; "No Pipeline instance found" then means wait and retry, not that Unity is gone. Write long C# as files (your file tool) and keep tool-call arguments short.
- Keep the editor open and its graphics settings as they are.
