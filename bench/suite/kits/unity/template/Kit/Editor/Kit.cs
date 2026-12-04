// ERNIE Unity kit helpers (MIT). Call from the `script` tool: command "eval", args {"code": "return Kit.Size(\"Pagoda\");"}
// 1 unit = 1 m, Y is up. Every helper returns a short text report; nothing here reads the wall clock.
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class Kit
{
    // ---------- materials
    /// A lit material in the active pipeline (URP Lit, or Standard). smoothness 0..1, emission is an HDR colour (null = none).
    public static Material Mat(string name, Color color, float smoothness = 0.3f, float metallic = 0f, Color? emission = null)
    {
        var sh = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
        var m = new Material(sh) { name = name };
        m.SetColor("_BaseColor", color); m.SetColor("_Color", color);
        m.SetFloat("_Smoothness", smoothness); m.SetFloat("_Glossiness", smoothness); m.SetFloat("_Metallic", metallic);
        if (emission.HasValue) { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", emission.Value); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; }
        return m;
    }

    // ---------- building blocks (size is the full size in metres, position is the centre)
    public static GameObject Box(string name, Vector3 center, Vector3 size, Material m, Transform parent = null, float yRot = 0)
        => Prim(PrimitiveType.Cube, name, center, size, m, parent, yRot);
    public static GameObject Cylinder(string name, Vector3 center, float diameter, float height, Material m, Transform parent = null)
        => Prim(PrimitiveType.Cylinder, name, center, new Vector3(diameter, height / 2f, diameter), m, parent, 0);   // Unity's cylinder is 2 m tall
    public static GameObject Sphere(string name, Vector3 center, float diameter, Material m, Transform parent = null)
        => Prim(PrimitiveType.Sphere, name, center, Vector3.one * diameter, m, parent, 0);
    public static GameObject Group(string name, Transform parent = null)
    { var g = new GameObject(name); if (parent) g.transform.SetParent(parent, false); return g; }

    static GameObject Prim(PrimitiveType t, string name, Vector3 c, Vector3 s, Material m, Transform parent, float yRot)
    {
        var g = GameObject.CreatePrimitive(t); g.name = name;
        if (parent) g.transform.SetParent(parent, false);
        g.transform.localPosition = c; g.transform.localScale = s; g.transform.localRotation = Quaternion.Euler(0, yRot, 0);
        if (m) g.GetComponent<Renderer>().sharedMaterial = m;
        return g;
    }

    // ---------- measuring
    /// World-space bounds of every renderer under the named object.
    public static Bounds BoundsOf(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>();
        if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.zero);
        var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds); return b;
    }

    /// Real size of one object and its children, e.g. "Pagoda: 12.0 m wide (x) x 31.5 m tall (y) x 12.0 m deep (z), base at y=0.00".
    public static string Size(string name)
    {
        var go = Find(name); if (!go) return Missing(name);
        var b = BoundsOf(go);
        return $"{name}: {b.size.x:F1} m wide (x) x {b.size.y:F1} m tall (y) x {b.size.z:F1} m deep (z), base at y={b.min.y:F2}, centre ({b.center.x:F1}, {b.center.y:F1}, {b.center.z:F1}), {go.GetComponentsInChildren<Renderer>().Length} renderers";
    }

    /// The named object alone: front, right, back, left (15 degrees up) and a black-on-white silhouette, in one PNG.
    /// Everything else is hidden while it renders. Read the size line it returns: the views auto-fit and hide scale errors.
    public static string Turntable(string name, string outPath = "Captures/turntable.png", int size = 400)
    {
        var go = Find(name); if (!go) return Missing(name);
        var b = BoundsOf(go);
        // hide every renderer and light that is not part of this object (siblings under a shared parent included)
        var mine = new System.Collections.Generic.HashSet<Renderer>(go.GetComponentsInChildren<Renderer>());
        var hiddenR = Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(r => r.enabled && !mine.Contains(r)).ToList();
        var hiddenL = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l => l.enabled).ToList();
        foreach (var r in hiddenR) r.enabled = false; foreach (var l in hiddenL) l.enabled = false;
        bool fog = RenderSettings.fog; RenderSettings.fog = false;              // fog would grey the views and the silhouette
        bool asyncSh = ShaderUtil.allowAsyncCompilation; ShaderUtil.allowAsyncCompilation = false;   // no cyan placeholders
        var camGo = new GameObject("_KitCam"); var cam = camGo.AddComponent<Camera>();
        var lightGo = new GameObject("_KitLight"); var light = lightGo.AddComponent<Light>();
        light.type = LightType.Directional; light.intensity = 1.3f; lightGo.transform.rotation = Quaternion.Euler(40, -30, 0);
        var sheet = new Texture2D(size * 5, size, TextureFormat.RGB24, false);
        var rt = new RenderTexture(size, size, 24);
        try
        {
            cam.targetTexture = rt; cam.fieldOfView = 30; cam.clearFlags = CameraClearFlags.SolidColor;
            float dist = Mathf.Max(b.extents.magnitude, 0.01f) / Mathf.Sin(Mathf.Deg2Rad * 15f) * 1.05f;
            cam.nearClipPlane = dist * 0.01f; cam.farClipPlane = dist * 4f;
            for (int i = 0; i < 5; i++)
            {
                float yaw = i < 4 ? i * 90f : 0f;
                cam.transform.position = b.center + Quaternion.Euler(15, yaw, 0) * new Vector3(0, 0, -dist);
                cam.transform.LookAt(b.center);
                bool sil = i == 4;
                cam.backgroundColor = sil ? Color.white : new Color(0.80f, 0.82f, 0.85f);
                var saved = sil ? Silhouette(go) : null;
                cam.Render();
                if (saved != null) Restore(saved);
                RenderTexture.active = rt;
                var tile = new Texture2D(size, size, TextureFormat.RGB24, false);
                tile.ReadPixels(new Rect(0, 0, size, size), 0, 0); tile.Apply();
                sheet.SetPixels(i * size, 0, size, size, tile.GetPixels()); Object.DestroyImmediate(tile);
            }
            sheet.Apply();
            var full = Abs(outPath); Directory.CreateDirectory(Path.GetDirectoryName(full));
            File.WriteAllBytes(full, sheet.EncodeToPNG());
            return $"turntable: {outPath} (front, right, back, left, silhouette)\n{Size(name)}";
        }
        finally
        {
            RenderTexture.active = null; cam.targetTexture = null;
            Object.DestroyImmediate(rt); Object.DestroyImmediate(sheet); Object.DestroyImmediate(camGo); Object.DestroyImmediate(lightGo);
            foreach (var r in hiddenR) r.enabled = true; foreach (var l in hiddenL) l.enabled = true;
            RenderSettings.fog = fog; ShaderUtil.allowAsyncCompilation = asyncSh;
        }
    }

    /// Scene health: cameras, lights, missing or error materials, objects that fell below the ground, the hierarchy roots.
    public static string Check(float groundY = -1f)
    {
        var sb = new StringBuilder();
        var rs = Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None);
        var broken = rs.Where(r => r.sharedMaterials.Any(m => m == null || m.shader == null || m.shader.name == "Hidden/InternalErrorShader")).Select(r => r.name).ToList();
        var below = rs.Where(r => r.bounds.max.y < groundY).Select(r => r.name).ToList();
        var cams = Object.FindObjectsByType<Camera>(FindObjectsSortMode.None).Where(c => c.name != "_KitCam").ToList();
        var lights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None);
        sb.AppendLine($"scene: {EditorSceneManager.GetActiveScene().path} ({(EditorSceneManager.GetActiveScene().isDirty ? "unsaved changes" : "saved")})");
        sb.AppendLine($"renderers {rs.Length}, cameras {cams.Count} (main: {(Camera.main ? Camera.main.name : "NONE")}), lights {lights.Length}");
        sb.AppendLine(broken.Count == 0 ? "materials: ok" : $"MISSING/ERROR materials (render pink) on {broken.Count}: {string.Join(", ", broken.Take(8))}");
        sb.AppendLine(below.Count == 0 ? "nothing below the ground" : $"BELOW y={groundY} (fell or misplaced) {below.Count}: {string.Join(", ", below.Take(8))}");
        sb.Append("roots: " + string.Join(", ", SceneRoots().Select(r => r.name)));
        return sb.ToString();
    }

    /// Save the active scene (to path if it has none yet, e.g. "Assets/Scenes/Main.unity").
    public static string Save(string path = "Assets/Scenes/Main.unity")
    {
        var s = EditorSceneManager.GetActiveScene();
        var p = string.IsNullOrEmpty(s.path) ? path : s.path;
        Directory.CreateDirectory(Path.GetDirectoryName(Abs(p)));
        return EditorSceneManager.SaveScene(s, p) ? $"saved {p}" : $"FAILED to save {p}";
    }

    /// A fresh empty scene (no default objects).
    public static string NewScene() { EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); return "new empty scene"; }

    // ---------- internals
    static GameObject Find(string name) => GameObject.Find(name) ?? SceneRoots().SelectMany(r => r.GetComponentsInChildren<Transform>(true)).FirstOrDefault(t => t.name == name)?.gameObject;
    static string Missing(string name) => $"no GameObject named '{name}'. Roots: {string.Join(", ", SceneRoots().Select(r => r.name))}";
    static GameObject[] SceneRoots() => EditorSceneManager.GetActiveScene().GetRootGameObjects();
    static string Abs(string p) => Path.IsPathRooted(p) ? p : Path.Combine(Directory.GetParent(Application.dataPath).FullName, p);
    static System.Collections.Generic.List<(Renderer, Material[])> Silhouette(GameObject go)
    {
        var black = new Material(Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color"));
        black.SetColor("_BaseColor", Color.black); black.SetColor("_Color", Color.black);
        var saved = go.GetComponentsInChildren<Renderer>().Select(r => (r, r.sharedMaterials)).ToList();
        foreach (var (r, ms) in saved) r.sharedMaterials = Enumerable.Repeat(black, ms.Length).ToArray();
        return saved;
    }
    static void Restore(System.Collections.Generic.List<(Renderer, Material[])> saved) { foreach (var (r, ms) in saved) r.sharedMaterials = ms; }
}
