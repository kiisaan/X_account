#!/usr/bin/env python3
"""data/ の記録から日報・週報・月報を作る。"""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))
TITLES = {"daily": "日報", "weekly": "週報", "monthly": "月報"}
PREVIOUS = {"daily": "前日", "weekly": "前週", "monthly": "前月"}
SUMS = [("posts", "投稿数"), ("views", "Threads表示数"), ("likes", "いいね"),
        ("replies", "返信"), ("note_views", "note閲覧数")]


def load(root, name):
    with open(root / "data" / f"{name}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def period(kind, day):
    if kind == "daily":
        return day, day
    if kind == "weekly":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6)
    start = day.replace(day=1)
    return start, (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)


def within(rows, start, end):
    return [r for r in rows if start <= date.fromisoformat(r["date"]) <= end]


def total(rows, key):
    """記録が1つもなければ0ではなくNoneを返す。"""
    values = [int(r[key]) for r in rows if r[key]]
    return sum(values) if values else None


def latest(rows, key):
    values = [(r["date"], int(r[key])) for r in rows if r[key]]
    return max(values)[1] if values else None


def line(label, now, before, unit=""):
    shown = "未取得" if now is None else f"{now:,}{unit}"
    diff = "-" if now is None or before is None else f"{now - before:+,}{unit}"
    return f"| {label} | {shown} | {diff} |"


def build(root, kind, day):
    start, end = period(kind, day)
    prev_start, prev_end = period(kind, start - timedelta(days=1))
    metrics, sales = load(root, "metrics"), load(root, "sales")
    now, before = within(metrics, start, end), within(metrics, prev_start, prev_end)
    sold, sold_before = within(sales, start, end), within(sales, prev_start, prev_end)

    span = f"{start}" if start == end else f"{start} 〜 {end}"
    out = [f"# {TITLES[kind]} {span}", "", "## 判断してほしいこと", ""]
    pending = [d for d in load(root, "decisions") if d["status"] == "open"]
    out += [f"- **{d['question']}**（推奨: {d['recommendation']}）" for d in pending] or ["なし"]

    out += ["", "## 数字", "", f"| 項目 | 結果 | {PREVIOUS[kind]}比 |", "|---|---:|---:|"]
    out.append(line("売上（手取り・記録分）", total(sold, "net") or 0,
                    total(sold_before, "net") or 0, "円"))
    out.append(line("販売件数（記録分）", len(sold), len(sold_before), "件"))
    out += [line(label, total(now, key), total(before, key)) for key, label in SUMS]
    out.append(line("フォロワー", latest(now, "followers"), latest(before, "followers")))
    days = (end - start).days + 1
    recorded = len({r["date"] for r in now})
    if recorded < days:
        out += ["", f"注意: {days}日のうち{recorded}日分しか数字の記録がありません。"]

    out += ["", "## やったこと", ""]
    done = within(load(root, "activity"), start, end)
    out += [f"- {a['department']}: {a['summary']}" for a in done] or ["記録なし"]
    return "\n".join(out) + "\n"


def filename(kind, day):
    if kind == "daily":
        return f"{day}.md"
    if kind == "weekly":
        year, week, _ = day.isocalendar()
        return f"{year}-W{week:02d}.md"
    return f"{day:%Y-%m}.md"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=TITLES)
    p.add_argument("--date", type=date.fromisoformat,
                   default=datetime.now(JST).date() - timedelta(days=1))
    a = p.parse_args()
    path = ROOT / "reports" / a.kind / filename(a.kind, a.date)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build(ROOT, a.kind, a.date), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
