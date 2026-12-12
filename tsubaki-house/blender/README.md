# ブロックアウト（Blender、1単位 = 1m）

`build_blockout.py` は `params.json` を読み込んで、`tsubaki_master.blend` と cluster用の FBX を作る。寸法を変えるときは **params.json だけを直す**（スクリプトに数字を直接書かない）。

```
blender --background --python build_blockout.py -- --render
```

出力は `out/` に入る（Gitには入れない）。

- `tsubaki_master.blend`：コレクション `COL_visual`（見た目）／`COL_collision`（当たり判定）／`LOGO`（差し替えるロゴ）／`REF`（見取り図の画像。references/ にある場合だけ）
- `export/cluster/tsubaki_cluster.fbx`：読み込み直して、床が 30.118 × 20.872m・スケール 1.0 になることを確認済み（2026-12-12、Blender 5.3.1）
- `clearance_report.md`：主な動線の幅のチェック
- `preview_top.png`：真上からの図（縮小版を `preview_top.jpg` としてリポジトリに置いた）

## 今の状態（2026-12-12）
- 推定表の確認が済み、Phase 1 v0.4 の値を params.json に入れた。高さの値ごとの区分（中／仮）は `heights_status` に書いてある。
- 左側の客席は、壁際のボックス席3組にした（ユーザーの記憶）。DJブースの前は通路なし（ユーザーの記憶）。
- 動線の幅チェック：**すべての区間がOK**（不足0か所）。ダンスフロアは見取り図どおりの17.2 × 8.7m。
- 周りのルーバー天井（2.4m）は見た目だけで、当たり判定はない。真上からの図では隠している。
- ロゴは板ポリゴン1枚とマテリアル1つ。画像（`textures/logo/*.png`）を置けば自動で貼られる。画像がないあいだはピンク色の仮表示。
