#!/usr/bin/env python3
"""予定時刻を過ぎた投稿を1件だけ公開する。何度起動しても同じ投稿は重複しない。

終了コード: 0=正常 1=投稿の失敗、または予定から2時間以上の遅れ
"""
import csv
import json
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from check_posts import check
from threads_api import ContainerDead, Threads, ThreadsError

ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))
SLOT_TIMES = {"morning": time(7, 30), "noon": time(12, 10), "night": time(21, 0)}
GRACE = timedelta(hours=3)        # これより遅れた投稿は出さない
LATE = timedelta(hours=2)         # これより遅れたら知らせる
REPLY_GRACE = timedelta(hours=12)  # 結果の返信は本文より長く再試行する
FIELDS = ["id", "status", "creation_id", "thread_id", "reply_creation_id", "reply_id", "updated_at"]


def load_state(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def save_state(path, state):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(state.values())


def load_posts(root, settings):
    posts = []
    for name in settings["approved_files"]:
        posts += json.loads((root / name).read_text(encoding="utf-8"))
    return posts


def run(root, now, api):
    """(メッセージ一覧, 問題があったか) を返す。"""
    settings = json.loads((root / "content/settings.json").read_text(encoding="utf-8"))
    if not settings["enabled"]:
        return ["自動投稿は停止中"], False
    start = date.fromisoformat(settings["start_date"])
    posts = load_posts(root, settings)
    errors = check(posts)
    if errors:
        return ["品質チェック不合格のため投稿しない", *errors], True

    path = root / "data/posted.csv"
    state = load_state(path)
    log, problem = [], False

    def update(post_id, **values):
        row = state.setdefault(post_id, dict.fromkeys(FIELDS, "") | {"id": post_id})
        row.update(values, updated_at=now.isoformat(timespec="minutes"))
        save_state(path, state)  # 途中で落ちても続きから再開できるよう、毎回保存する
        return row

    for post in sorted(posts, key=lambda p: (p["day"], SLOT_TIMES[p["slot"]])):
        due = datetime.combine(start + timedelta(days=post["day"] - 1), SLOT_TIMES[post["slot"]], JST)
        if due > now:
            break
        row = state.get(post["id"]) or {}
        delay = now - due
        if row.get("status") in ("done", "skipped"):
            continue
        posted = row.get("status") == "posted"
        if delay > (REPLY_GRACE if posted else GRACE):
            update(post["id"], status="done" if posted else "skipped")
            log.append(f"{post['id']}: 時間切れのため{'返信' if posted else '投稿'}を見送り")
            problem = True
            continue
        try:
            if not posted:
                row = publish_main(api, post, row, update)
                log.append(f"{post['id']}: 投稿した")
            if post.get("reply") and not row.get("reply_id"):
                publish_part(api, post["id"], post["reply"], row, update, "reply_creation_id",
                             "reply_id", "done", reply_to=row["thread_id"])
                log.append(f"{post['id']}: 結果を返信した")
            else:
                update(post["id"], status="done")
        except ThreadsError as e:
            log.append(f"{post['id']}: 失敗（次回の起動で再試行） {e}")
            problem = problem or delay > LATE or "code=190" in str(e)
            if posted:
                continue  # 返信の失敗で次の投稿を止めない
        break  # 1回の起動で扱うのは1件だけ
    return log or ["投稿する予定なし"], problem


def publish_main(api, post, row, update):
    # 記録の保存に失敗した場合に備え、同じ本文が公開済みでないか確認する
    for item in api.recent():
        if (item.get("text") or "").strip() == post["text"].strip():
            return update(post["id"], status="posted", thread_id=item["id"])
    return publish_part(api, post["id"], post["text"], row, update, "creation_id", "thread_id", "posted")


def publish_part(api, post_id, text, row, update, draft_key, result_key, status, reply_to=None):
    draft = row.get(draft_key)
    if not draft:
        draft = api.create(text, reply_to)
        update(post_id, **{draft_key: draft})
    try:
        result = api.publish(draft)
    except ContainerDead:
        update(post_id, **{draft_key: ""})
        raise
    return update(post_id, status=status, **{result_key: result})


def main():
    settings = json.loads((ROOT / "content/settings.json").read_text(encoding="utf-8"))
    token = os.environ.get("THREADS_TOKEN", "")
    if settings["enabled"] and not token:
        print("THREADS_TOKENが設定されていない")
        return 1
    log, problem = run(ROOT, datetime.now(JST), Threads(token))
    print("\n".join(log))
    return int(problem)


if __name__ == "__main__":
    sys.exit(main())
