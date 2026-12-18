"""Synthetic data proves the application path needs no embedding model or external LLM."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kb import server
from kb.retrieve import BM25


class Lightweight(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        db = Path(root) / "fixture.db"
        con = sqlite3.connect(db)
        con.execute("create table facts(chunk_id, page, subject, value, unit, alias, metric, scope, per_day)")
        con.executemany("insert into facts values(?,?,?,?,?,?,?,?,?)", [
            ("a", 1, "鱼类", "123", "克", '["鱼"]', "每周摄入量", "week", None),
            ("b", 2, "鱼", "3", "次", "[]", "每周食用次数", "week", None),
            ("c", 3, "身体活动", "234", "步", "[]", "每日步数", "day", None),
            ("d", 4, "身体活动", "42", "分钟", "[]", "每周时长", "week", None)])
        con.commit()
        con.close()
        self.enterContext(patch.object(server, "DB", db))
        self.enterContext(patch.object(server, "_FACTS", None))
        rows = [{"id":str(n),"source":"demo","page":n,
                 "text":"演示关键词" if n==0 else "其他"} for n in range(25)]
        self.enterContext(patch.object(server, "_idx", return_value=(rows,BM25(rows))))
        self.heavy = [self.enterContext(patch(name, side_effect=AssertionError))
                      for name in ("kb.server.verify", "kb.rewrite.terms",
                                   "kb.server._vectors", "kb.server._reranker")]

    def tearDown(self):
        for mock in self.heavy:
            mock.assert_not_called()

    def test_metric(self):
        for text, expected in [("鱼一周吃几次","b"), ("鱼每周多少克","a"),
                               ("一周身体活动多久","d"), ("每天身体活动多少步","c")]:
            hit = server.search(text, lightweight=True)["results"][0]
            self.assertEqual(hit["chunk_id"], expected)
            self.assertEqual(hit["via"], "alias")

    def test_bm25(self):
        hit = server.search("演示关键词", lightweight=True)["results"][0]
        self.assertEqual(hit["via"], "bm25")
        self.assertGreaterEqual(hit["score"], server.MIN_SCORE)
        self.assertFalse(server.search("不存在", lightweight=True)["results"])

    def test_status(self):
        self.assertEqual(server.search("用药", lightweight=True)["status"], "blocked")
        for word in ("麻婆豆腐", "排骨饭", "芝麻糊"):
            self.assertNotEqual(server.search(word, lightweight=True).get("status"), "blocked")


if __name__ == "__main__":
    unittest.main()
