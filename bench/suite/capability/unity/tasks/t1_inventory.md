Implement an inventory system for a Unity 6 project (pure C#, no MonoBehaviour needed) at
`Assets/Scripts/Inventory/`, in an assembly definition named `Bench.Inventory`, namespace `Bench.Inventory`.

API (exact; hidden tests compile against it):

```csharp
public sealed class ItemDef { public string Id; public int MaxStack; public float Weight;  // per unit
    public ItemDef(string id, int maxStack, float weight); }
public struct Slot { public ItemDef Item; public int Count; public bool IsEmpty => Item == null || Count == 0; }
public class Inventory {
    public Inventory(int slotCount, float maxWeight);
    public IReadOnlyList<Slot> Slots { get; }
    public float TotalWeight { get; }
    public event System.Action<int> SlotChanged;          // slot index; once per changed slot per call
    public int Add(ItemDef item, int count);              // returns how many did NOT fit
    public int Remove(string itemId, int count);          // returns how many were removed
    public int Count(string itemId);
    public bool Move(int from, int to);                   // false if from is empty
    public string ToJson();
    public static Inventory FromJson(string json, System.Func<string, ItemDef> lookup);
}
```

Rules:
- `Add` tops up existing stacks of that item first (lowest index first), then fills empty slots (lowest index
  first). It stops at `MaxStack` per slot, at free slots, and at `maxWeight`; whatever doesn't fit is returned.
- `Remove` takes from the highest-index stacks of that item first. Emptied slots become empty (`Item == null`).
- `Move`: into an empty slot, moves the stack; same item, merges up to `MaxStack` (the rest stays in `from`);
  different item, swaps.
- `ToJson`/`FromJson` round-trip slot layout, counts and the weight limit (items are referenced by `Id`).
- `count <= 0` or a null item throws `ArgumentException`; a slot index out of range throws
  `ArgumentOutOfRangeException`.

Write your own EditMode tests in `Assets/Tests/Inventory/` and run them in batchmode before you finish. Write
`README.md` with how you ran them and the results.
