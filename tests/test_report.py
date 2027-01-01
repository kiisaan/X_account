import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import report


class ReportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "data").mkdir()
        self.write("metrics", "date,posts,views,likes,replies,followers,note_views\n"
                   "2027-01-03,1,100,1,0,5,\n2027-01-04,3,1200,2,1,10,\n2027-01-05,3,300,2,1,8,\n")
        self.write("sales", "date,item,source,gross,net\n2027-01-05,a,note,500,427\n")
        self.write("activity", "date,department,summary\n2027-01-04,制作部,投稿を作成\n")
        self.write("decisions", "id,date,question,recommendation,status,answer\n"
                   "1,2027-01-01,未決の件,案A,open,\n2,2027-01-01,決定済みの件,案B,closed,案B\n")

    def write(self, name, text):
        (self.root / "data" / f"{name}.csv").write_text(text, encoding="utf-8")

    def test_weekly_totals_and_comparison(self):
        r = report.build(self.root, "weekly", date(2027, 1, 6))
        self.assertIn("2027-01-04 〜 2027-01-10", r)
        self.assertIn("| Threads表示数 | 1,500 | +1,400 |", r)
        self.assertIn("| フォロワー | 8 | +3 |", r)
        self.assertIn("| 売上（手取り・記録分） | 427円 | +427円 |", r)
        self.assertIn("7日のうち2日分", r)

    def test_missing_is_not_zero(self):
        r = report.build(self.root, "daily", date(2027, 1, 4))
        self.assertIn("| note閲覧数 | 未取得 | - |", r)
        self.assertNotIn("注意:", r)

    def test_only_open_decisions(self):
        r = report.build(self.root, "daily", date(2027, 1, 4))
        self.assertIn("未決の件", r)
        self.assertNotIn("決定済みの件", r)

    def test_month_and_year_boundaries(self):
        self.assertEqual(report.period("monthly", date(2027, 2, 10)),
                         (date(2027, 2, 1), date(2027, 2, 28)))
        self.assertEqual(report.period("monthly", date(2026, 12, 31)),
                         (date(2026, 12, 1), date(2026, 12, 31)))
        self.assertEqual(report.filename("weekly", date(2027, 1, 1)), "2026-W53.md")


if __name__ == "__main__":
    unittest.main()
