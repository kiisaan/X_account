# 自動投稿の設定手順

トークンやパスワードは、チャットやファイルに書かない。GitHubのSecretsにだけ入れる。

## 1. Threadsアカウント

名前、画像、プロフィールは `content/cycle01/account.md` のとおりに設定する。プロフィールは**公開**にする（非公開だと自動投稿の許可が90日で切れる）。

## 2. 自動投稿の許可（Meta）

1. https://developers.facebook.com/ に登録し、アプリを作る。用途は「Threads APIにアクセス」を選ぶ。
2. 用途の「カスタマイズ」で、次の権限を追加する。
   `threads_basic` `threads_content_publish` `threads_manage_replies` `threads_read_replies` `threads_manage_insights`
3. アプリの役割で、自分のThreadsアカウントを「Threadsテスター」に追加する。
4. Threads側の「設定 → アカウント → ウェブサイトの許可」で招待を承認する。
5. アプリのThreads設定画面でユーザートークンを発行する。画面が違う場合は、ここで止めて相談する。

自分のアカウントだけで使うため、アプリの公開や審査は不要の見込み。

## 3. GitHub

1. リポジトリの Settings → Secrets and variables → Actions → New repository secret
2. 名前は `THREADS_TOKEN`、値に手順2のトークンを入れる。

ここまでで自動投稿を始められる。

## 4. Cloudflare（抜け対策、開始後でもよい）

1. 無料アカウントを作る。
2. GitHubで、このリポジトリのActions書き込みだけを許可したfine-grained tokenを作る。
3. `cloudflare/` の内容でWorkerを作り、`GITHUB_TOKEN` と `GITHUB_REPO` を設定する。

## トークンの期限

Threadsのトークンは60日で切れる。自動更新は未実装のため、**開始から50日以内に実装する**。

## 開始と停止

`content/settings.json` の `enabled` を `true` にし、`start_date` に1日目の日付を入れると始まる。`false` にすると止まる。
ワークフローは `main` ブランチにあるときだけ動く。
