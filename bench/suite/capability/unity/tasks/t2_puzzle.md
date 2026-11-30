In the Unity 6 project, build a small physics puzzle room, entirely by editor script (no hand-edited scene YAML):

- Scene `Assets/Scenes/Puzzle.unity`: a closed room, a player capsule (`CharacterController` or `Rigidbody`), two
  pushable crates (`Rigidbody`), two pressure plates, and a door. The door opens only while both plates are held down
  (by crates or the player), and closes again when either is released. A goal trigger sits behind the door.
- Components (exact names; a hidden probe uses them): `PressurePlate` with `public bool IsPressed`, `Door` with
  `public bool IsOpen`, and `PuzzleGoal` with `public bool Reached` and a static `event System.Action Completed`.
- An editor script `Assets/Editor/BuildPuzzle.cs` with `public static void Build()` that creates the scene from nothing,
  runnable via `-executeMethod BuildPuzzle.Build`.
- A PlayMode test `Assets/Tests/Puzzle/PuzzleSolveTest.cs` that loads the scene and **solves it by simulated input or
  forces** (no teleporting the player through the door, no setting `IsOpen` directly), then asserts `Reached`.
- A Linux player build at `Build/Puzzle.x86_64` via `Assets/Editor/BuildPlayer.cs` (`public static void Linux()`).

Run the build script, your test and the player build in batchmode. Write `README.md`: the design, how the solver test
works, and the batchmode lines you ran.
