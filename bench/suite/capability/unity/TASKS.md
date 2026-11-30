# Unity

Tool: **Unity 6 LTS** on **Nautilus**. Two ways to drive it, and each run records which:
- **batchmode CLI** (default, comparable across models): the model edits files and runs
  `Unity -batchmode -nographics -projectPath P -runTests ...` or `-executeMethod` over SSH to Nautilus;
- **MCP bridge** (a Unity editor MCP server on Nautilus, reached from Nimo): closer to how people will use it; record
  the bridge and version.
If the editor runs on Nautilus's GPU while ERNIE runs on Nimo's iGPU, say so: the model side is still a stock
Strix Halo.

| Arm | Task | Graded by |
|---|---|---|
| `un_t1_inventory` | `tasks/t1_inventory.md`: a pure C# inventory system to a fixed API | `hidden/InventoryTests.cs`: 18 EditMode NUnit tests (stacking order, weight limit, remove order, move/merge/swap, events, JSON round-trip, argument errors) |
| `un_t2_puzzle` | `tasks/t2_puzzle.md`: a physics puzzle room built by editor script, solved by its own PlayMode test, plus a Linux player build | `hidden/PuzzleProbe.cs` PlayMode probe: room loads, plate→door wiring, the model's solver completes the room, build exists |
| `un_t3_pagoda` | `tasks/t3_pagoda.md`: a URP pagoda scene with a 15 s Timeline cinematic recorded to MP4 | video checks + `../../BENCH.md` rubric |

Hidden tests go into `Assets/Tests/Hidden/` after the arm ends, then:
`Unity -batchmode -nographics -projectPath P -runTests -testPlatform EditMode -testResults results.xml -logFile -`

What separates models here: `.meta`/GUID and asmdef plumbing, writing scenes by editor script rather than by hand-edited
YAML, Unity 6 API changes (`rigidbody.velocity` → `linearVelocity`, `FindObjectsByType`), and whether it actually runs
the test runner before reporting.
