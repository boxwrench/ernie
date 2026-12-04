// Walk around in Play mode (MIT): WASD to move, mouse (hold right button) to look, Shift to run, Q/E down/up.
// Uses the old Input Manager if it is enabled, else the Input System; does nothing in edit mode.
using UnityEngine;

public class WalkCamera : MonoBehaviour
{
    public float speed = 4f, runMultiplier = 3f, lookSpeed = 2f;
    float yaw, pitch;

    void Start() { var e = transform.eulerAngles; yaw = e.y; pitch = e.x; }

    void Update()
    {
        Vector3 move = Vector3.zero; Vector2 look = Vector2.zero; bool run = false, lookHeld = false;
#if ENABLE_INPUT_SYSTEM
        var k = UnityEngine.InputSystem.Keyboard.current; var m = UnityEngine.InputSystem.Mouse.current;
        if (k != null)
        {
            move = new Vector3((k.dKey.isPressed ? 1 : 0) - (k.aKey.isPressed ? 1 : 0), (k.eKey.isPressed ? 1 : 0) - (k.qKey.isPressed ? 1 : 0),
                               (k.wKey.isPressed ? 1 : 0) - (k.sKey.isPressed ? 1 : 0));
            run = k.leftShiftKey.isPressed;
        }
        if (m != null) { lookHeld = m.rightButton.isPressed; look = m.delta.ReadValue() * 0.1f; }
#else
        move = new Vector3(Input.GetAxis("Horizontal"), (Input.GetKey(KeyCode.E) ? 1 : 0) - (Input.GetKey(KeyCode.Q) ? 1 : 0), Input.GetAxis("Vertical"));
        run = Input.GetKey(KeyCode.LeftShift); lookHeld = Input.GetMouseButton(1);
        look = new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y"));
#endif
        if (lookHeld) { yaw += look.x * lookSpeed; pitch = Mathf.Clamp(pitch - look.y * lookSpeed, -80, 80); transform.rotation = Quaternion.Euler(pitch, yaw, 0); }
        var flat = Quaternion.Euler(0, yaw, 0);
        transform.position += (flat * new Vector3(move.x, 0, move.z) + Vector3.up * move.y) * speed * (run ? runMultiplier : 1) * Time.deltaTime;
    }
}
