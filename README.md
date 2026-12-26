# yahoo-board-x-feed
# Yahoo! Finance board momentum to X

Yahoo!ファイナンスの銘柄掲示板から表示件数を30分ごとに取得し、
前回値から増加した銘柄を上位10件、Xへ自動投稿するGitHub Actionsです。

## セットアップ

1. X Developer Portalでアプリを作成し、Read and Write権限のOAuth 1.0aキーを取得
2. リポジトリの **Settings > Secrets and variables > Actions** を開く
3. 以下のRepository secretsを登録
   - `X_API_KEY`
   - `X_API_SECRET`
   - `X_ACCESS_TOKEN`
   - `X_ACCESS_TOKEN_SECRET`
4. Actionsタブから`Yahoo board momentum to X`を手動実行

初回実行では基準値を保存して終了し、次回実行から増加ランキングを投稿します。

## 動作

- 30分ごと、または手動実行
- Yahoo!ファイナンスのページから上位候補を抽出
- 各掲示板の表示件数を取得
- 前回スナップショットとの差分を計算
- 増加した銘柄を最大10件ツイート

取得元のHTML構造や件数表示により、候補や件数の抽出に失敗する場合があります。