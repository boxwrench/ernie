// Fly-through recorder for sharing (added after the run; not part of ERNIE's build). Renders frames from an offscreen
// camera along a keyframed path, as a pure function of time: Record(outDir, w, h, fps, start, count).
using System.IO;
using UnityEditor;
using UnityEngine;

public static class FlyThrough
{
    struct K { public float t; public Vector3 p, look; public K(float t, Vector3 p, Vector3 l) { this.t = t; this.p = p; look = l; } }

    // time (s), camera position, look-at point. Pagoda at the origin (32 m), steps toward -z, torii at z = -34, pond at (-13, -16).
    static readonly K[] Keys =
    {
        new K(0,  new Vector3(0, 1.7f, -46),   new Vector3(0, 9, 0)),     // walk up to the torii
        new K(4,  new Vector3(0, 1.9f, -31),   new Vector3(0, 11, 0)),    // through it
        new K(8,  new Vector3(0, 2.4f, -20),   new Vector3(0, 14, 0)),    // up the lantern path
        new K(11, new Vector3(-15, 10, -36),   new Vector3(0, 14, 0)),    // rise back over the pond and the trees
        new K(15, new Vector3(-40, 12, -12),   new Vector3(0, 14, 0)),    // wide orbit
        new K(19, new Vector3(-31, 11, 19),    new Vector3(0, 15, 0)),
        new K(23, new Vector3(0, 10, 38),      new Vector3(0, 15, 0)),
        new K(27, new Vector3(31, 7, 19),      new Vector3(0, 14, 0)),
        new K(31, new Vector3(30, 4, -20),     new Vector3(0, 13, 0)),
        new K(33, new Vector3(6, 4, -29),      new Vector3(0, 13, 0)),
        new K(36, new Vector3(-18, 1.5f, -34), new Vector3(0, 13, 0)),    // low across the pond, looking up
    };
    public static float Duration => Keys[Keys.Length - 1].t;

    static Vector3 CR(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float u) =>
        0.5f * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u * u * u);

    static void Sample(float t, out Vector3 p, out Vector3 look)
    {
        int i = 0; while (i < Keys.Length - 2 && t >= Keys[i + 1].t) i++;
        float u = Mathf.Clamp01((t - Keys[i].t) / (Keys[i + 1].t - Keys[i].t));
        K a = Keys[Mathf.Max(i - 1, 0)], b = Keys[i], c = Keys[i + 1], d = Keys[Mathf.Min(i + 2, Keys.Length - 1)];
        p = CR(a.p, b.p, c.p, d.p, u); look = CR(a.look, b.look, c.look, d.look, u);
    }

    public static string Record(string outDir = "Recordings/frames", int w = 1920, int h = 1080, int fps = 30, int start = 0, int count = -1)
    {
        int total = Mathf.RoundToInt(Duration * fps); if (count < 0) count = total - start;
        var dir = Path.Combine(Directory.GetParent(Application.dataPath).FullName, outDir); Directory.CreateDirectory(dir);
        var src = Camera.main;
        var go = new GameObject("_FlyCam"); var cam = go.AddComponent<Camera>();
        if (src) cam.CopyFrom(src); cam.fieldOfView = 50; cam.nearClipPlane = 0.1f; cam.farClipPlane = 1000;
        var rt = new RenderTexture(w, h, 24) { antiAliasing = 8 }; var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        bool asyncSh = ShaderUtil.allowAsyncCompilation; ShaderUtil.allowAsyncCompilation = false;
        try
        {
            cam.targetTexture = rt;
            for (int f = start; f < Mathf.Min(start + count, total); f++)
            {
                Sample(f / (float)fps, out var p, out var look);
                cam.transform.position = p; cam.transform.LookAt(look);
                cam.Render();
                RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
                File.WriteAllBytes(Path.Combine(dir, $"f_{f:0000}.png"), tex.EncodeToPNG());
            }
            return $"frames {start}..{Mathf.Min(start + count, total) - 1} of {total} -> {outDir}";
        }
        finally
        {
            ShaderUtil.allowAsyncCompilation = asyncSh; RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(tex); Object.DestroyImmediate(go);
        }
    }
}
