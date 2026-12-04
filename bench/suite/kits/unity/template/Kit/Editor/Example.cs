// A working example scene (MIT): a small three-tier pagoda on a grass island, sun, camera with the walk controller.
// Build it: script tool, command "eval", args {"code": "return Example.Build();"}  Copy this file to start your own.
using UnityEngine;

public static class Example
{
    public static string Build()
    {
        Kit.NewScene();
        var red = Kit.Mat("RedLacquer", new Color(0.55f, 0.08f, 0.06f), 0.45f);
        var roof = Kit.Mat("RoofTile", new Color(0.13f, 0.15f, 0.18f), 0.25f);
        var stone = Kit.Mat("Stone", new Color(0.45f, 0.44f, 0.42f), 0.1f);
        var grass = Kit.Mat("Grass", new Color(0.20f, 0.35f, 0.14f), 0.05f);
        var lantern = Kit.Mat("Lantern", new Color(1f, 0.75f, 0.4f), 0.2f, 0f, new Color(4f, 2.4f, 0.9f));

        Kit.Cylinder("Island", new Vector3(0, -0.5f, 0), 40f, 1f, grass);

        var pagoda = Kit.Group("Pagoda");                                         // 3 tiers, about 12 m tall
        Kit.Box("Plinth", new Vector3(0, 0.4f, 0), new Vector3(9, 0.8f, 9), stone, pagoda.transform);
        float y = 0.8f;
        for (int tier = 0; tier < 3; tier++)
        {
            float w = 6f - tier * 1.4f, h = 2.6f - tier * 0.3f;
            Kit.Box($"Walls{tier}", new Vector3(0, y + h / 2, 0), new Vector3(w, h, w), red, pagoda.transform);
            y += h;
            Kit.Box($"Roof{tier}", new Vector3(0, y + 0.2f, 0), new Vector3(w + 2.4f, 0.4f, w + 2.4f), roof, pagoda.transform);
            for (int k = 0; k < 4; k++)                                            // lanterns under the eave corners
            {
                float sx = (k % 2 == 0 ? 1 : -1) * (w / 2 + 0.9f), sz = (k < 2 ? 1 : -1) * (w / 2 + 0.9f);
                Kit.Box($"Lantern{tier}_{k}", new Vector3(sx, y - 0.4f, sz), new Vector3(0.35f, 0.5f, 0.35f), lantern, pagoda.transform);
            }
            y += 0.4f;
        }
        Kit.Cylinder("Spire", new Vector3(0, y + 1.2f, 0), 0.3f, 2.4f, Kit.Mat("Gold", new Color(0.9f, 0.7f, 0.25f), 0.8f, 1f), pagoda.transform);

        var sun = new GameObject("Sun").AddComponent<Light>();                  // low warm sun, behind-left of the camera
        sun.type = LightType.Directional; sun.color = new Color(1f, 0.85f, 0.7f); sun.intensity = 1.4f; sun.shadows = LightShadows.Soft;
        sun.transform.rotation = Quaternion.Euler(30, 30, 0);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.55f, 0.62f, 0.75f); RenderSettings.ambientEquatorColor = new Color(0.45f, 0.42f, 0.4f); RenderSettings.ambientGroundColor = new Color(0.18f, 0.16f, 0.14f);
        RenderSettings.fog = true; RenderSettings.fogColor = new Color(0.7f, 0.74f, 0.8f); RenderSettings.fogMode = FogMode.Exponential; RenderSettings.fogDensity = 0.008f;

        var camGo = new GameObject("Main Camera") { tag = "MainCamera" };          // eye height 1.7 m, 18 m out
        var cam = camGo.AddComponent<Camera>(); cam.fieldOfView = 55; cam.farClipPlane = 1000;
        camGo.AddComponent<AudioListener>(); camGo.AddComponent<WalkCamera>();
        camGo.transform.position = new Vector3(0, 1.7f, -18); camGo.transform.LookAt(new Vector3(0, 5, 0));

        return Kit.Save("Assets/Scenes/Example.unity") + "\n" + Kit.Size("Pagoda") + "\n" + Kit.Check();
    }
}
