# cluster テスト用スペースに上げる手順（Mac）

所要時間の目安：初回は30分〜1時間（Unityのインストール時間は除く）。手順は Cluster Creator Kit 公式ドキュメント（docs.cluster.mu、2026-12-12 確認）に沿っている。

## 0. 準備（初回だけ）
1. **Unity Hub** を入れ、**Unity 6000.2.6f2** を入れる（公式の推奨バージョン）。追加モジュールは **Android Build Support**、**iOS Build Support**、**Windows Build Support (Mono)** の3つ。
2. clusterのテンプレートプロジェクトを入手する：https://github.com/ClusterVR/ClusterCreatorKitTemplate の「Code > Download ZIP」。解凍して、Unity Hubの「リストに追加」でそのフォルダを指定する。
3. プロジェクトを開いたら、メニュー「**Cluster > ワールドアップロード**」を開く。「**Webでトークンを発行**」を押すと、clusterのサイトの「アクセストークン」ページが開くので、「トークン作成」を押す。できたトークンをUnityの画面に貼り付けて「**このトークンを使用**」を押せば、ログイン完了。

## 1. ツバキハウスのファイルを入れる
1. GitHubの kutora-honyaku を開き、ブランチを `claude/tsubaki-house-data-dimensions-pxytib` に切り替えて「Code > Download ZIP」。
2. 解凍した中の `tsubaki-house/unity/Assets/Tsubaki` フォルダを、テンプレートプロジェクトの `Assets` フォルダの中にコピーする。
   - 中身：`tsubaki_cluster.fbx`（モデル）と `Editor/TsubakiSceneSetup.cs`（シーンを組み立てるスクリプト）
3. Unityに戻ると自動で読み込まれる。メニューに「**Tsubaki**」が増えていればOK。

## 2. シーンを組み立てる
1. メニュー「**Tsubaki > テスト用シーンを組み立てる**」を押す。
2. 完了の画面で次の2点を確認する：
   - **床の大きさが「30.12 × 20.87 m」**になっている（1単位=1mで正しく取り込めている）
   - 出現位置が「目印どおり」になっている
3. `Assets/Tsubaki/Tsubaki_Test.unity` が開いた状態になる。

## 3. アップロード（最初は通常のアップロード）
公式の手順では、「テスト用にアップロード」は通常のアップロードを一度してからでないと使えない。通常のアップロードをしても、**ワールドは公開されず、自分しか入れない**。
1. メニュー「**Cluster > ワールドアップロード**」を開く。
2. 「ワールド > 新規作成」で新しいワールドを作る。名前は例えば「ツバキハウス（テスト）」。
3. 「‘ワールド名’としてアップロードする」→「アップロード」。
4. 全項目に「Success」と出たら完了（マウスを動かしていないと止まって見えることがある、と公式に書かれている）。
5. **ここでファイルの大きさが分かる**：アップロード画面に「**Android メインシーン サイズ**」「iOS …」「Windows …」「Mac …」がMB単位で表示される。`test-checklist.md` に書き写す。

## 4. テスト用スペースで歩く
1. clusterアプリで、開発者メニューからテスト用スペースに入る（操作方法は cluster のヘルプページ）。
2. 2回目からは、「テスト用にアップロード」で、試したい機種（例：Android だけ）を選んで上げると速い。テスト用スペースにはすぐ反映される。
3. `test-checklist.md` の項目を順に試し、結果を書き込む。Quest を持っていれば、Quest でも試す（いちばん厳しい機種）。

## うまくいかないとき
- **「MainCamera タグのカメラがある」と言われる**：シーンにある Main Camera を消す（スクリプトで作ったシーンには入っていない）。
- **メニューに Tsubaki が出ない**：Console のエラーを見る。Creator Kit が入っていないと、スクリプトがエラーになる（テンプレートプロジェクトなら入っている）。
- **床の大きさが30.12 × 20.87 m でない**：FBX を選び、Inspector の Model タブで Scale Factor が 1、Convert Units にチェックがあるかを確認する。
- 結果やエラー文は、そのままチャットに貼ってもらえれば直します。
