"""用预设的排序检查评测算法，测试时无需启动 Ollama。"""

import unittest

from kb.metrics import evaluate
from kb.sample import CASES, sample_docs


class MetricsTest(unittest.TestCase):
    def test_sample_and_perfect_search(self):
        docs = sample_docs()
        by_id = {(d.metadata["source"], d.metadata["chunk"]): d for d in docs}
        self.assertEqual(len(by_id), len(docs))
        answers = {q: by_id[source, chunk] for q, source, chunk in CASES}
        report = evaluate(lambda q, k: [answers[q]])
        self.assertEqual(report["hits"], 6)
        self.assertEqual(report["hit_rate"], 1)
        self.assertEqual(report["mrr"], 1)

    def test_ranking_and_cutoff(self):
        # 每题都返回休假制度的前两条。只有前两题能命中。
        docs = sample_docs()
        report = evaluate(lambda q, k: docs[:2], k=2)
        self.assertEqual([r["rank"] for r in report["rows"]], [1, 2, None, None, None, None])
        self.assertAlmostEqual(report["hit_rate"], 2 / 6)
        self.assertAlmostEqual(report["mrr"], (1 + 1 / 2) / 6)
        top_one = evaluate(lambda q, k: docs[:2], k=1)
        self.assertEqual(top_one["hits"], 1)

    def test_empty_search(self):
        report = evaluate(lambda q, k: [])
        self.assertEqual(report["hits"], 0)
        self.assertEqual(report["mrr"], 0)

    def test_invalid_k(self):
        with self.assertRaises(ValueError):
            evaluate(lambda q, k: [], k=0)
