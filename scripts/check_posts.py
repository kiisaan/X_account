#!/usr/bin/env python3
"""投稿案の品質チェック。問題があれば一覧を出して終了コード1を返す。"""
import json
import sys
from collections import Counter

LIMIT = 500  # Threadsの1投稿あたりの文字数上限
BANNED = ["必ず", "絶対", "霊視", "不幸", "呪", "祟", "稼げ", "儲か", "治る", "治り", "別れ", "最下位"]
SLOTS = ["morning", "noon", "night"]


def length(text):
    """Threadsの数え方に合わせ、絵文字はUTF-8のバイト数で数える。"""
    def size(c):
        emoji = ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF or 0x2B00 <= ord(c) <= 0x2BFF \
            or c in "\ufe0f\u200d"
        return len(c.encode()) if emoji else 1
    return sum(map(size, text))


def check(posts):
    errors = []
    for p in posts:
        for field in ("text", "reply"):
            text = p.get(field) or ""
            if length(text) > LIMIT:
                errors.append(f"{p['id']}: {field}が{LIMIT}文字を超えている")
            errors += [f"{p['id']}: 禁止表現「{w}」" for w in BANNED if w in text]
        if not p["text"].strip():
            errors.append(f"{p['id']}: 本文が空")
        if p["slot"] not in SLOTS:
            errors.append(f"{p['id']}: 時間帯が不正")
        if p["type"] == "choice" and not p.get("reply"):
            errors.append(f"{p['id']}: 選択型なのに結果がない")
    for label, keys in (("ID", [p["id"] for p in posts]), ("本文", [p["text"] for p in posts]),
                        ("予約枠", [(p["day"], p["slot"]) for p in posts])):
        errors += [f"{label}が重複: {k}" for k, n in Counter(keys).items() if n > 1]
    return errors


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    found = check(data)
    print("\n".join(found) or f"OK: {len(data)}本")
    sys.exit(bool(found))
