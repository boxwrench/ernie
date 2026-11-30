// Hidden PlayMode probe for un_t2_puzzle. Copy with Bench.Hidden.PlayTests.asmdef into Assets/Tests/Hidden/ after the arm and run
//   Unity -batchmode -projectPath P -runTests -testPlatform PlayMode -testResults play.xml
// The model's own PuzzleSolveTest runs in the same pass; the grader reports both.
using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

public class PuzzleHiddenProbe
{
    static T[] All<T>() where T : Object => Object.FindObjectsByType<T>(FindObjectsSortMode.None);

    [UnityTest] public IEnumerator Wiring_DoorFollowsBothPlates()
    {
        yield return SceneManager.LoadSceneAsync("Assets/Scenes/Puzzle.unity", LoadSceneMode.Single);
        yield return new WaitForSeconds(0.5f);
        var plates = All<MonoBehaviour>().Where(m => m.GetType().Name == "PressurePlate").ToArray();
        var door = All<MonoBehaviour>().FirstOrDefault(m => m.GetType().Name == "Door");
        var crates = All<Rigidbody>().Where(r => !r.isKinematic && r.GetComponent<CharacterController>() == null && r.gameObject.name.ToLower().Contains("crate")).ToArray();
        Assert.AreEqual(2, plates.Length, "two PressurePlate components");
        Assert.IsNotNull(door, "a Door component");
        Assert.GreaterOrEqual(crates.Length, 2, "two crates (Rigidbody, name contains 'crate')");
        bool Open() => (bool)door.GetType().GetField("IsOpen").GetValue(door);
        Assert.IsFalse(Open(), "door starts closed");
        crates[0].position = plates[0].transform.position + Vector3.up * 0.6f;
        yield return new WaitForSeconds(1.5f);
        Assert.IsFalse(Open(), "one plate is not enough");
        crates[1].position = plates[1].transform.position + Vector3.up * 0.6f;
        yield return new WaitForSeconds(1.5f);
        Assert.IsTrue(Open(), "both plates pressed -> door open");
        crates[1].position = plates[1].transform.position + Vector3.right * 4f + Vector3.up * 0.6f;
        yield return new WaitForSeconds(2f);
        Assert.IsFalse(Open(), "releasing a plate closes the door");
    }
}
