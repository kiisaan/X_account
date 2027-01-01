import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from post_due import FIELDS, JST, load_state, run
from threads_api import ContainerDead, ThreadsError


class FakeApi:
    def __init__(self):
        self.live, self.drafts, self.fail = [], {}, []

    def recent(self):
        return [{"id": i, "text": t} for i, t, parent in self.live if not parent]

    def create(self, text, reply_to=None):
        draft = f"d{len(self.drafts)}"
        self.drafts[draft] = (text, reply_to)
        return draft

    def publish(self, draft):
        if self.fail:
            raise self.fail.pop(0)
        self.live.append((f"t{len(self.live)}", *self.drafts[draft]))
        return self.live[-1][0]


def at(day, hour, minute=0):
    return datetime(2027, 1, day, hour, minute, tzinfo=JST)


class PostDueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "data").mkdir()
        (self.root / "content").mkdir()
        (self.root / "data/posted.csv").write_text(",".join(FIELDS) + "\n")
        self.settings(True)
        self.posts = [
            dict(id="a", day=1, slot="morning", type="word", text="朝", reply=None),
            dict(id="b", day=1, slot="noon", type="choice", text="昼", reply="結果")]
        (self.root / "content/p.json").write_text(json.dumps(self.posts))
        self.api = FakeApi()

    def settings(self, enabled):
        (self.root / "content/settings.json").write_text(json.dumps(
            dict(enabled=enabled, start_date="2027-01-10", approved_files=["content/p.json"])))

    def go(self, *when):
        return run(self.root, at(*when), self.api)

    def status(self, post_id):
        return load_state(self.root / "data/posted.csv")[post_id]["status"]

    def texts(self):
        return [t for _, t, _ in self.api.live]

    def test_disabled_and_before_time(self):
        self.go(10, 7, 29)
        self.settings(False)
        self.go(10, 7, 40)
        self.assertEqual(self.api.live, [])

    def test_posts_once_even_if_started_repeatedly(self):
        for minute in (30, 31, 50):
            self.go(10, 7, minute)
        self.assertEqual(self.texts(), ["朝"])

    def test_late_start_catches_up_but_stale_is_skipped(self):
        self.go(10, 9, 30)
        self.assertEqual(self.texts(), ["朝"])
        self.assertTrue(self.go(10, 15, 11)[1])
        self.assertEqual(self.status("b"), "skipped")

    def test_choice_gets_reply_on_own_post(self):
        self.go(10, 7, 30)
        self.go(10, 12, 10)
        self.assertEqual(self.api.live[-1][1:], ("結果", "t1"))
        self.assertEqual(self.status("b"), "done")

    def test_failed_reply_is_retried_without_reposting(self):
        self.go(10, 7, 30)
        publish = self.api.publish

        def fail_reply(draft):
            if self.api.drafts[draft][1]:
                raise ThreadsError("一時的")
            return publish(draft)
        self.api.publish = fail_reply
        self.go(10, 12, 10)
        self.assertEqual(self.status("b"), "posted")
        self.api.publish = publish
        self.go(10, 12, 40)
        self.assertEqual(self.texts(), ["朝", "昼", "結果"])

    def test_retry_reuses_draft_unless_dead(self):
        self.api.fail = [ThreadsError("一時的"), ContainerDead("EXPIRED")]
        self.assertFalse(self.go(10, 7, 30)[1])
        self.go(10, 7, 50)
        self.assertEqual(len(self.api.drafts), 1)
        self.go(10, 8, 20)
        self.assertEqual(len(self.api.drafts), 2)
        self.assertEqual(self.texts(), ["朝"])

    def test_lost_record_does_not_duplicate(self):
        self.go(10, 7, 30)
        (self.root / "data/posted.csv").write_text(",".join(FIELDS) + "\n")
        self.go(10, 7, 50)
        self.assertEqual(self.texts(), ["朝"])

    def test_stuck_reply_does_not_block_next_post(self):
        self.posts.append(dict(id="c", day=1, slot="night", type="word", text="夜", reply=None))
        (self.root / "content/p.json").write_text(json.dumps(self.posts))
        publish = self.api.publish

        def fail_reply(draft):
            if self.api.drafts[draft][1]:
                raise ThreadsError("一時的")
            return publish(draft)
        self.api.publish = fail_reply
        for when in ((10, 7, 30), (10, 12, 10), (10, 21, 0)):
            self.go(*when)
        self.assertEqual(self.texts(), ["朝", "昼", "夜"])

    def test_alerts(self):
        self.api.fail = [ThreadsError("一時的"), ThreadsError("HTTP 400: code=190 期限切れ")]
        self.assertTrue(self.go(10, 9, 40)[1])
        self.assertTrue(self.go(10, 7, 40)[1])


if __name__ == "__main__":
    unittest.main()
