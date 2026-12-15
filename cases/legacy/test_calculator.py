import csv
import unittest
from datetime import date, timedelta
from pathlib import Path

from app.agent.graph import claim_graph
from app.config.products import TERMS

class TestCalculator(unittest.TestCase):
    def test_forty_verdicts(self):
        anchor = date(2026, 12, 2)
        with Path(__file__).with_name("cases.csv").open(encoding="utf-8-sig", newline="") as stream:
            cases = list(csv.DictReader(stream))
        self.assertEqual(len(cases), 40)
        for row in cases:
            with self.subTest(case=row["id"]):
                policy = dict(start=anchor.isoformat(), end=(anchor + timedelta(days=29)).isoformat(),
                              paid=bool(int(row["already_paid"])), limit=int(row["limit"]),
                              deductible=200, terms=TERMS)
                happened = (anchor + timedelta(days=int(row["day_offset"]))).isoformat()
                result = claim_graph.invoke(dict(policy=policy, event=row["event"], happened=happened,
                                                 damage=int(row["damage"])))["result"]
                expected = int(row["expected_amount"])
                self.assertEqual(result["approved"], expected > 0)
                self.assertEqual(result["amount"], expected)
                self.assertEqual("+".join(c["clause"] for c in result["citations"]), row["expected_clauses"])
                for cite in result["citations"]:
                    self.assertEqual(cite["text"], TERMS[cite["clause"]])
