# X_account

Threadsとnoteを使い、AIが調査・制作・投稿・分析を担当する「AI会社」の運営リポジトリ。
オーナー（人間）は数字の確認と重要な決定だけを行う。

- 会社の仕組みと権限: [docs/company.md](docs/company.md)
- テーマ調査: [docs/research/2027-01-theme.md](docs/research/2027-01-theme.md)
- 自動投稿の設定手順: [docs/setup.md](docs/setup.md)
- 報告書: `reports/daily` `reports/weekly` `reports/monthly`

## 報告書を作る

```bash
python3 scripts/report.py daily --date 2027-01-01
python3 scripts/report.py weekly --date 2027-01-03   # その日を含む月〜日
python3 scripts/report.py monthly --date 2027-01-31  # その日を含む月
python3 -m unittest discover tests
```

`--date` を省くと日本時間の前日が対象になる。

## データ

| ファイル | 内容 |
|---|---|
| `data/metrics.csv` | 1日1行の数字。取得できなかった項目は0ではなく空欄にする |
| `data/sales.csv` | 売上1件ごと。`net` は手数料を引いた額 |
| `data/activity.csv` | 各部署が行ったこと |
| `data/decisions.csv` | オーナーへの相談。`status` は `open` か `closed` |
