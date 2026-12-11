# KSBC2027 Instagram自動投稿

関西学生ビジネスコンテスト2027のエントリー募集投稿を、**毎日8:00・12:00・20:00の1日3件、3枚のカルーセル投稿**としてInstagramへ自動で投稿する仕組みです。
期間は2026/12/12〜12/31、全60件（画像180枚）です。

- 1枚目：朝はホームページの内容（得られるもの・エントリーの流れ・書類審査・審査のポイント・ミッション・立ち上げた理由・約束・大切にしていること）、昼は大会の紹介・よくある質問・テーマ企業・アイデアのヒント、夜は「締切まであと○日」のカウントダウン（12/31は「LAST」）
- 2枚目：大会の情報を1つずつ（参加資格・チーム・テーマ企業・本戦・締切・エントリーの流れ・大会概要・ビジョン・運営メンバー紹介）
- 3枚目：エントリーへの呼びかけ（4パターン）
- 背景は180枚すべて違うデザインです。数式モチーフ26種類（バラ曲線・リサージュ・黄金比・トゥルシェ・ボロノイ・多面体・波形・木の枝分かれ・素数・バウハウス・網点・カージオイド・スピログラフ・ドラゴン曲線・ヒルベルト曲線・等高線・ワイヤーフレームの街など）×配色7通りに、流線・アトラクタ・完全グラフ・空の写真（昼・夕焼け・月夜）を加えて、1枚ずつ割り当てています（`patterns.py`）

## 中身

| ファイル | 役割 |
| --- | --- |
| `content/make_posts.py` | 60件の文章とキャプションを作る。内容を変えるときはここを編集 |
| `content/posts.json` | 上のスクリプトが作った投稿データ |
| `render.py` | 投稿画像（1080×1350のJPEG、1投稿3枚：`docs/img/<ID>-1.jpg`〜`-3.jpg`）と確認ページを `docs/` に作る |
| `patterns.py` | 180枚の背景（数式モチーフ×配色）を作る |
| `flowfield.py` | 流線・アトラクタ・完全グラフ・空の写真の背景を作る |
| `make_pdf.py` | 全投稿の一覧PDFを作る |
| `assets/` | KBロゴ（白・黒）、空の写真（青い背景の素材）、運営メンバーの写真（`people/`） |
| `docs/` | GitHub Pagesで公開するフォルダ。画像の公開URLになる |
| `docs/index.html` | 全60件の画像とキャプションを一覧で確認するページ |
| `publish.py` | 予定時刻を過ぎた未投稿を1件だけ、3枚のカルーセルとして投稿する |
| `.github/workflows/publish.yml` | 1日3回 `publish.py` を動かす |
| `state/posted.json` | 投稿済みの記録（同じ投稿を二重に出さないため） |

## セットアップ（初回だけ・30分ほど）

### 1. Instagramをプロアカウントにする
KSBCのInstagramアカウントで「設定 → アカウントの種類とツール → プロアカウントに切り替える」を開き、**ビジネス**を選びます。

### 2. Metaの開発者アプリを作ってトークンを取る
1. https://developers.facebook.com/ にログインし、「アプリを作成」を押します。ユースケースは「Instagramでメッセージとコンテンツを管理」を選びます。
2. 「Instagram APIとInstagramログイン」の設定画面で、KSBCのInstagramアカウントを追加します。
3. 同じ画面で**アクセストークンを生成**します。権限は `instagram_business_basic` と `instagram_business_content_publish` を許可します。
4. 表示されたトークンを控えます。これが長期トークンで、約60日間使えます（12/31の締切までは足ります）。

> トークンはパスワードと同じです。LINEやチャットに貼らず、次の手順のGitHub Secretにだけ入れてください。

### 3. GitHubにアップする
1. GitHubで新しいリポジトリを作ります（例：`ksbc-insta-auto`）。**Public**にしてください。画像をGitHub Pagesで公開するのに必要です。トークンはSecretに入るので公開されません。
2. このフォルダの中身をすべてpushします。

```bash
cd ksbc-insta-auto
git init && git add . && git commit -m "KSBC2027 自動投稿"
git branch -M main
git remote add origin https://github.com/<ユーザー名>/ksbc-insta-auto.git
git push -u origin main
```

### 4. GitHub Pagesを有効にする
リポジトリの「Settings → Pages」で、Sourceを「Deploy from a branch」、Branchを `main`、フォルダを `/docs` にします。
数分後、`https://<ユーザー名>.github.io/ksbc-insta-auto/` で投稿一覧が見られるようになります。**ここで60件（180枚）すべてを確認してください。**

### 5. トークンと画像URLを登録する
「Settings → Secrets and variables → Actions」で登録します。

- **Secrets** タブ → New repository secret
  - `IG_ACCESS_TOKEN`：手順2で控えたトークン
- **Variables** タブ → New repository variable
  - `IMAGE_BASE_URL`：`https://<ユーザー名>.github.io/ksbc-insta-auto/img`

### 6. テストする
「Actions → Instagram自動投稿 → Run workflow」で、`dry_run` を `1` のまま実行します。
ログに「投稿予定なし」または投稿予定の内容が出れば準備完了です。あとは毎日8:00・12:00・20:00に自動で投稿されます。

## 運用

- **止めたいとき**：Variablesに `PAUSED` = `1` を追加すると、投稿が止まります。消せば再開します。
- **内容を直したいとき**：`content/make_posts.py` を編集し、`python3 content/make_posts.py` と `python3 render.py` を実行してpushします。`render.py` には `pip install playwright cairocffi numpy` と `playwright install chromium` が必要です。背景の流線は `flowfield.py` が数式（ノイズの渦）から毎回描きます。
- **時刻のずれ**：GitHubの予約実行は混雑すると数分〜数十分遅れることがあります。予定から3時間以上遅れた投稿は飛ばし、まとめて連投はしません。
- **上限**：APIでの投稿はアカウントごとに24時間で50件までです。カルーセルは1件と数えるので、1日3件のこの仕組みは心配ありません。
- **ストーリー**：この仕組みはフィード投稿だけです。ストーリーはリンクスタンプを付けたいので、手動で出すのがおすすめです。
