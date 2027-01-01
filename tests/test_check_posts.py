import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_posts import check


def post(**kw):
    return {"id": "a", "day": 1, "slot": "noon", "type": "word", "text": "おつかれさま", **kw}


class CheckPostsTest(unittest.TestCase):
    def test_good_post(self):
        self.assertEqual(check([post()]), [])

    def test_bad_posts(self):
        for bad in (post(text="必ず当たる"), post(text="あ" * 501), post(text=" "),
                    post(type="choice"), post(slot="dawn"), post(reply="霊視の結果")):
            self.assertTrue(check([bad]), bad)

    def test_duplicates(self):
        self.assertEqual(len(check([post(), post()])), 3)


if __name__ == "__main__":
    unittest.main()
