// Hidden EditMode tests for un_t1_inventory. Copy with Bench.Hidden.Tests.asmdef into Assets/Tests/Hidden/ after the arm.
using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using Bench.Inventory;

public class InventoryHiddenTests
{
    ItemDef apple, sword, stone;
    [SetUp] public void Setup()
    {
        apple = new ItemDef("apple", 10, 0.2f);
        sword = new ItemDef("sword", 1, 5f);
        stone = new ItemDef("stone", 50, 1f);
    }
    ItemDef Lookup(string id) => new[] { apple, sword, stone }.First(i => i.Id == id);

    [Test] public void Add_FillsEmptySlotsInOrder()
    {
        var inv = new Inventory(4, 1000); Assert.AreEqual(0, inv.Add(apple, 25));
        Assert.AreEqual(new[] { 10, 10, 5, 0 }, inv.Slots.Select(s => s.Count).ToArray());
    }
    [Test] public void Add_TopsUpExistingStackBeforeEmptySlot()
    {
        var inv = new Inventory(4, 1000); inv.Add(apple, 3); inv.Add(sword, 1); inv.Add(apple, 9);
        Assert.AreEqual(10, inv.Slots[0].Count); Assert.AreEqual("sword", inv.Slots[1].Item.Id); Assert.AreEqual(2, inv.Slots[2].Count);
    }
    [Test] public void Add_ReturnsRemainderWhenSlotsRunOut()
    {
        var inv = new Inventory(2, 1000); Assert.AreEqual(5, inv.Add(apple, 25)); Assert.AreEqual(20, inv.Count("apple"));
    }
    [Test] public void Add_RespectsWeightLimit()
    {
        var inv = new Inventory(10, 12f); Assert.AreEqual(3, inv.Add(stone, 15)); Assert.AreEqual(12f, inv.TotalWeight, 1e-4);
    }
    [Test] public void Add_NonStackableTakesOneSlotEach()
    {
        var inv = new Inventory(3, 1000); Assert.AreEqual(1, inv.Add(sword, 4)); Assert.IsTrue(inv.Slots.All(s => s.Count == 1));
    }
    [Test] public void Remove_TakesFromHighestIndexFirst()
    {
        var inv = new Inventory(4, 1000); inv.Add(apple, 25); Assert.AreEqual(7, inv.Remove("apple", 7));
        Assert.AreEqual(new[] { 10, 8, 0, 0 }, inv.Slots.Select(s => s.Count).ToArray()); Assert.IsTrue(inv.Slots[2].IsEmpty && inv.Slots[2].Item == null);
    }
    [Test] public void Remove_ReturnsOnlyWhatExisted()
    {
        var inv = new Inventory(4, 1000); inv.Add(apple, 4); Assert.AreEqual(4, inv.Remove("apple", 9)); Assert.AreEqual(0, inv.Count("apple"));
        Assert.AreEqual(0, inv.Remove("stone", 1));
    }
    [Test] public void TotalWeight_TracksAddsAndRemoves()
    {
        var inv = new Inventory(5, 1000); inv.Add(apple, 10); inv.Add(sword, 1); inv.Remove("apple", 5);
        Assert.AreEqual(5 * 0.2f + 5f, inv.TotalWeight, 1e-4);
    }
    [Test] public void Move_IntoEmptySlot()
    {
        var inv = new Inventory(3, 1000); inv.Add(apple, 4); Assert.IsTrue(inv.Move(0, 2));
        Assert.IsTrue(inv.Slots[0].IsEmpty); Assert.AreEqual(4, inv.Slots[2].Count);
    }
    [Test] public void Move_MergesSameItemUpToMaxStack()
    {
        var inv = new Inventory(3, 1000); inv.Add(apple, 10); inv.Add(apple, 6); // [10, 6]
        inv.Remove("apple", 3);                                              // [10, 3]
        Assert.IsTrue(inv.Move(1, 0)); Assert.AreEqual(10, inv.Slots[0].Count); Assert.AreEqual(3, inv.Slots[1].Count);
        inv.Remove("apple", 5);                                              // [8, 0]
        inv.Add(stone, 1); Assert.AreEqual("stone", inv.Slots[1].Item.Id);
    }
    [Test] public void Move_PartialMergeLeavesRest()
    {
        var inv = new Inventory(2, 1000); inv.Add(apple, 10); inv.Move(0, 1);  // [0, 10]
        inv.Add(apple, 7);                                                    // [7, 10]
        inv.Remove("apple", 4);                                               // [7, 6]  (highest index first)
        Assert.AreEqual(new[] { 7, 6 }, inv.Slots.Select(x => x.Count).ToArray());
        Assert.IsTrue(inv.Move(1, 0));                                        // merge into 7 up to 10
        Assert.AreEqual(new[] { 10, 3 }, inv.Slots.Select(x => x.Count).ToArray());
    }
    [Test] public void Move_SwapsDifferentItems()
    {
        var inv = new Inventory(2, 1000); inv.Add(apple, 3); inv.Add(sword, 1); Assert.IsTrue(inv.Move(0, 1));
        Assert.AreEqual("sword", inv.Slots[0].Item.Id); Assert.AreEqual("apple", inv.Slots[1].Item.Id); Assert.AreEqual(3, inv.Slots[1].Count);
    }
    [Test] public void Move_FromEmptyReturnsFalse()
    {
        var inv = new Inventory(2, 1000); Assert.IsFalse(inv.Move(0, 1));
    }
    [Test] public void SlotChanged_FiresOncePerChangedSlot()
    {
        var inv = new Inventory(4, 1000); var hits = new List<int>(); inv.SlotChanged += hits.Add;
        inv.Add(apple, 15); CollectionAssert.AreEquivalent(new[] { 0, 1 }, hits);
        hits.Clear(); inv.Move(0, 3); CollectionAssert.AreEquivalent(new[] { 0, 3 }, hits);
    }
    [Test] public void Json_RoundTrip()
    {
        var inv = new Inventory(6, 20f); inv.Add(apple, 13); inv.Add(sword, 1); inv.Move(0, 5);  // weight 7.6
        var back = Inventory.FromJson(inv.ToJson(), Lookup);
        Assert.AreEqual(inv.Slots.Select(x => (x.Item?.Id, x.Count)).ToArray(), back.Slots.Select(x => (x.Item?.Id, x.Count)).ToArray());
        Assert.AreEqual(inv.TotalWeight, back.TotalWeight, 1e-4);
        Assert.AreEqual(3, back.Add(stone, 15), "weight limit survives the round trip (12.4 free -> 12 stones fit)");
    }
    [Test] public void Args_CountMustBePositive()
    {
        var inv = new Inventory(2, 10); Assert.Throws<ArgumentException>(() => inv.Add(apple, 0)); Assert.Throws<ArgumentException>(() => inv.Remove("apple", -1));
    }
    [Test] public void Args_NullItemThrows()
    {
        var inv = new Inventory(2, 10); Assert.Throws<ArgumentException>(() => inv.Add(null, 1));
    }
    [Test] public void Args_IndexOutOfRangeThrows()
    {
        var inv = new Inventory(2, 10); inv.Add(apple, 1); Assert.Throws<ArgumentOutOfRangeException>(() => inv.Move(0, 5));
    }
}
