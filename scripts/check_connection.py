#!/usr/bin/env python3
"""Threadsへの接続を読み取りだけで確認する。投稿はしない。

実行記録は公開される場合があるため、トークンもアカウント名も表示しない。
"""
import os
import sys

from threads_api import Threads, ThreadsError

CHECKS = [
    ("アカウントの確認", "me", {"fields": "id"}),
    ("投稿の許可", "me/threads_publishing_limit", {"fields": "quota_usage"}),
    ("表示数の取得", "me/threads_insights", {"metric": "views"}),
    ("返信の取得", "me/replies", {"fields": "id", "limit": 1}),
]


def main():
    token = os.environ.get("THREADS_TOKEN", "")
    if not token:
        print("NG THREADS_TOKENが設定されていない")
        return 1
    if token != token.strip():
        print("NG トークンの前後に空白や改行が入っている")
        return 1
    api, failed = Threads(token), False
    for label, path, params in CHECKS:
        try:
            api._call("GET", path, **params)
            print(f"OK {label}")
        except ThreadsError as e:
            failed = True
            print(f"NG {label}: {e}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
