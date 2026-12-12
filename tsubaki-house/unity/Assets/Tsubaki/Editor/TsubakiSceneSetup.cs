// ツバキハウス：テスト用シーンを自動で組み立てる（Cluster Creator Kit 3.4.0 / Unity 6000.2.6f2 で使う想定）
// メニュー「Tsubaki > テスト用シーンを組み立てる」を押すと、次のことを行う。
//   1. tsubaki_cluster.fbx の取り込み設定を 1単位=1m にそろえる
//   2. 新しいシーンにモデルを置く
//   3. 名前が col_ で始まるメッシュに当たり判定（MeshCollider）を付け、見た目（MeshRenderer）を外す
//   4. 目印 SPAWN_entrance の位置に Spawn Point（Entrance）を置き、SPAWN_look の方を向かせる
//   5. Despawn Height を高さ -10m に置く
//   6. 照明を1つ置く（MainCamera タグのカメラは、アップロード時のチェックで弾かれるので置かない）
//   7. Assets/Tsubaki/Tsubaki_Test.unity として保存し、床の大きさを表示する
using System.Linq;
using ClusterVR.CreatorKit.World.Implements.DespawnHeights;
using ClusterVR.CreatorKit.World.Implements.SpawnPoints;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class TsubakiSceneSetup
{
    const string FbxPath = "Assets/Tsubaki/tsubaki_cluster.fbx";
    const string ScenePath = "Assets/Tsubaki/Tsubaki_Test.unity";

    [MenuItem("Tsubaki/テスト用シーンを組み立てる")]
    static void Build()
    {
        var importer = AssetImporter.GetAtPath(FbxPath) as ModelImporter;
        if (importer == null)
        {
            EditorUtility.DisplayDialog("Tsubaki", FbxPath + " が見つかりません。Assets/Tsubaki フォルダごとコピーしてください。", "OK");
            return;
        }
        importer.globalScale = 1f;
        importer.useFileScale = true;
        importer.bakeAxisConversion = true;
        importer.addCollider = false;
        importer.importCameras = false;
        importer.importLights = false;
        importer.SaveAndReimport();

        if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath);
        var root = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
        root.name = "Tsubaki";
        PrefabUtility.UnpackPrefabInstance(root, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);

        int colliders = 0;
        foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
        {
            var go = mf.gameObject;
            if (go.name.StartsWith("col_"))
            {
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = mf.sharedMesh;
                var mr = go.GetComponent<MeshRenderer>();
                if (mr != null) Object.DestroyImmediate(mr);
                colliders++;
            }
            GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic);
        }

        var all = root.GetComponentsInChildren<Transform>(true);
        var spawnMark = all.FirstOrDefault(t => t.name == "SPAWN_entrance");
        var lookMark = all.FirstOrDefault(t => t.name == "SPAWN_look");
        var spawn = new GameObject("SpawnPoint_Entrance");
        spawn.transform.position = spawnMark != null ? spawnMark.position + Vector3.up * 0.05f : Vector3.up;
        if (spawnMark != null && lookMark != null)
        {
            var dir = lookMark.position - spawnMark.position;
            dir.y = 0;
            if (dir.sqrMagnitude > 0.01f) spawn.transform.rotation = Quaternion.LookRotation(dir);
        }
        spawn.AddComponent<SpawnPoint>(); // Spawn Type の初期値は Entrance

        var despawn = new GameObject("DespawnHeight");
        despawn.transform.position = new Vector3(0, -10, 0);
        despawn.AddComponent<DespawnHeight>();

        var lightGo = new GameObject("Directional Light");
        var light = lightGo.AddComponent<Light>();
        light.type = LightType.Directional;
        light.intensity = 1f;
        lightGo.transform.rotation = Quaternion.Euler(50, -30, 0);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight = new Color(0.45f, 0.45f, 0.45f);

        EditorSceneManager.SaveScene(scene, ScenePath);

        var floor = root.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "floor");
        var size = floor != null ? $"{floor.bounds.size.x:F2} × {floor.bounds.size.z:F2} m" : "（床が見つかりません）";
        var msg = $"シーンを保存しました：{ScenePath}\n\n" +
                  $"床の大きさ：{size}\n（30.12 × 20.87 m なら 1単位=1m で正しく取り込めています）\n\n" +
                  $"当たり判定：{colliders} 個\n" +
                  $"出現位置：{(spawnMark != null ? "目印どおり" : "目印が見つからないので原点の上")}";
        Debug.Log("[Tsubaki] " + msg.Replace("\n", " "));
        EditorUtility.DisplayDialog("Tsubaki", msg, "OK");
    }
}
