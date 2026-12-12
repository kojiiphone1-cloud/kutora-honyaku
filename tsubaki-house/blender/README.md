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
- 平面の配置は見取り図のとおり（`photo-estimates.md` の A表）。**確認待ちの推定値**。
- 高さはすべて仮の値で、写真からの推定ではない（params.json の `heights_m` の `_status` を参照）。
- 動線の幅チェックで不足が2か所ある：
  - DJブース前（ダンスフロアとDJ卓の間）：1.38m。必要な幅は1.8m
  - 左側の客席とダンスフロアの間：0.45m。必要な幅は1.2m
  - どちらも、写真の推定表を確認してもらったあとで、ダンスフロアを縮める（`"dance_floor_mode": "cautious"` で 15 × 8m）か、家具を動かして直す。歩けることを優先する。
- ロゴは板ポリゴン1枚とマテリアル1つ。画像（`textures/logo/*.png`）を置けば自動で貼られる。画像がないあいだはピンク色の仮表示。
