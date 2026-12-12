# 制作仕様：歩き回れる3D空間（cluster → VRChat）

作成：2026-12-12

## 1. 元データと書き出し
- 元データは **Blender**。**1単位 = 1m** にそろえる（Scene Properties > Units：Metric、Unit Scale 1.0、長さの単位 Meters）。
- ファイル構成（案）
  - `tsubaki_master.blend`：元データ。ここだけを編集する
  - `export/cluster/tsubaki_cluster.fbx`：cluster用（Unity 6000.2.6f2 + Cluster Creator Kit に取り込む）
  - `export/vrchat/tsubaki_vrchat.fbx`：VRChat用（評判を見てから。VRChat SDK に取り込む）
  - 書き出しの設定（FBX）：Apply Scalings = FBX All、Forward = -Z Forward、Up = Y Up、Apply Unit にチェック。Unityに取り込んだあと、Scale Factor 1 で 1m = 1 Unity単位 になることを、1m角の基準キューブで毎回確認する
- 各プラットフォーム用の調整（ポリゴンの削減、テクスチャ解像度、コライダー用の簡易メッシュ）は、元データの中で **コレクションを分けて** 持つ（例：`COL_collision`、`LOD_quest`）。cluster用とVRChat用の違いは書き出し時に選ぶだけにする。

## 2. cluster のアップロード上限（公式資料で確認した結果）

確認日：2026-12-12。docs.cluster.mu（Cluster Creator Kit 公式ドキュメント）の全159ページと、Creator Kit 本体（npm上のパッケージ `mu.cluster.cluster-creator-kit`、最新は **3.4.0**、2026-09-15公開）を確認した。

### 公式に書かれていたこと
| 項目 | 内容 | 出典 |
|---|---|---|
| Unity の推奨バージョン | Unity 6000.2.6f2（Creator Kit 3.0.0以上が必要） | docs.cluster.mu/creatorkit/installation/install-unity/ |
| ビルドの単位 | Windows / Mac / iOS / Android（QuestはAndroidに含まれる）ごとにAssetBundleを作ってアップロードする。テクスチャのプラットフォーム別設定はそのまま反映される | docs.cluster.mu/creatorkit/world/unity-spec/ |
| レンダリング | Built-in Render Pipeline。Android は OpenGL ES 3、iOS/Mac は Metal（geometry shader は動かない）。`#pragma target 3.5` 以下を推奨 | docs.cluster.mu/creatorkit/world/unity-spec/graphics/ |
| ライト | ピクセルライトは2つまで反映される（Pixel Light Count = 2）。リアルタイムの影は World Runtime Setting で切り替え | 同上 |
| 透過 | モバイルでは AlphaBlend と GrabPass が特に重い。不透明で済むデザインにするか、透過部分は AlphaCut を使う | 同上 |
| 鏡 | 鏡の中に別の鏡は映らない。複数の鏡が同時に見えないようにする | docs.cluster.mu/creatorkit/world-components/mirror/ |
| 鏡の解像度の上限 | Quest 768 / iOS・Android 1024 / それ以外 2048 | Creator Kit 3.4.0 のソースコード（Mirror.cs） |
| 使えるアセット | Post Processing 3.5.0、AudioLink 2.1.0-cluster.1、Timeline 1.8.8、Steam Audio 4.6.0 | docs.cluster.mu/creatorkit/world/unity-spec/asset/ |
| 必須の設定 | Entrance の Spawn Point が1つ以上、Despawn Height が1つ、足場になるコライダー | docs.cluster.mu/creatorkit/world/upload/ |

### 確認できなかったこと（未確認）
**ワールド全体のポリゴン数・テクスチャ容量・ファイルサイズの上限は、公式ドキュメントに書かれていなかった。** Creator Kit のコードにも、ワールド用の上限の数字はない（コードにある上限はクラフトアイテム・アクセサリー用だけ）。上限はアップロード時にサーバー側で判定されている可能性がある。

方針：記憶の数字は使わない。次のどちらかで確かめてから、ポリゴン数とテクスチャの予算を決める。
1. cluster のヘルプセンターや公式の告知に記載がないかを確認する（今の環境ではこのサイトへのアクセスが許可されていない。許可があれば調べる）
2. テスト用スペース（特定のプラットフォームだけアップロードできる）に試作をアップロードし、Android（Quest）ビルドのサイズと動作を実測する。いちばん厳しいのは Quest なので、そこを基準にする

## 3. 歩行のための寸法（写真からの推定より優先する）
アバターが引っかからずに歩けることを、写真から推定した寸法より優先する。cluster のアバターのコライダー寸法は公式ドキュメントに書かれていないので、以下は**安全側に取った設計上の仮値**。テスト用スペースで、背の高いアバターと三人称視点を使って確かめてから確定する。

| 項目 | 設計の最小値（仮） | 写真からの推定（参考） | 扱い |
|---|---|---|---|
| 主な通路の幅（入口〜フロア〜フードコーナー） | 1.8m | 不明 | 2人がすれ違える幅 |
| 客席の間の通路 | 1.2m | 不明 | |
| 開口部（扉・入口） | 幅1.2m × 高さ2.4m | 扉の高さ2.0m（推定） | 見た目の扉枠は2.0mにしても、当たり判定の開口は2.4m確保する |
| 歩けるところの天井高（当たり判定） | 2.6m | ルーバー天井の下端 2.1〜2.4m | **写真の値は使わない**。見た目のルーバーは2.4m付近に置き、当たり判定は付けない（見た目だけのメッシュにする） |
| 吊り物（ミラーボール・照明トラス）の下端 | 2.8m以上 | 不明 | 当たり判定なし |
| 段差 | 0.15m以下、または坂にする | ダンスフロアの段差は不明 | よじ登り動作がオンでも、段差は低くしておく |
| 家具の当たり判定 | 箱形の簡易コライダー。角を通路側にはみ出させない | — | ソファ・テーブル・スツールの細かい形状には当たり判定を付けない |

## 4. 店名ロゴは別素材にする
- ロゴは、メッシュ・マテリアル・テクスチャを独立させた**別素材**にする。
  - `logo_sign`（外の看板「FASION DISCO ツバキハウス 5F」系）
  - `logo_script`（筆記体「Tsubaki House」＋椿）
  - `logo_card`（ピンクのカードの白抜きゴシック「TSUBAKI HOUSE」）
- 各ロゴは、板ポリゴン1枚と専用のマテリアル1つにする。テクスチャは `textures/logo/` に分け、ファイルを差し替えるだけで変更できるようにする。Blender ではコレクション `LOGO` にまとめ、書き出しの時に外すこともできるようにする。
- 実在した店の名前とロゴなので、公開前に扱いを決める必要がある（差し替え用の架空ロゴも同じ仕組みで用意しておく）。

## 5. VRChat（後で）
評判を見てから作業する。その時点で VRChat 公式資料の上限を確認する（今回は調べていない）。
