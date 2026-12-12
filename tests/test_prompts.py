import csv
import os
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from app.agent.graph import claim_graph, offer_graph
from app.config.products import TERMS
from app.utils.helpers import money


class ExplanationTest(unittest.TestCase):
    def test_offer_explains_terms_without_credentials(self):
        offer = {
            "id": "headphones",
            "name": "Наушники Bluetooth",
            "price": 3499,
            "category": "Гаджеты",
            "premium": 99,
            "limit": 3299,
            "terms": TERMS,
            "coverage": ("drop", "liquid"),
            "explanation": [
                "За 99 ₽ полис на 30 дней покрывает случайное падение или пролив жидкости.",
                "Выплата покрывает подтверждённый ущерб в пределах 3 299 ₽.",
                "Кража, потеря, износ, заводской дефект и события вне перечня покрытия исключены.",
            ],
        }
        with patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "", "GIGACHAT_API_KEY": ""}):
            out = offer_graph.invoke({"offer": offer, "question": "А если украдут?"})["result"]

        self.assertIn("Кража", out["answer"])
        self.assertEqual(out["source"], "Условия полиса")


class VerdictPromptBenchmarkTest(unittest.TestCase):
    def test_forty_cases_verdict_pipeline(self):
        anchor = date(2026, 12, 2)
        with Path(__file__).with_name("cases.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))

        passed = 0
        for row in rows:
            policy = {
                "start": anchor.isoformat(),
                "end": (anchor + timedelta(days=29)).isoformat(),
                "paid": bool(int(row["already_paid"])),
                "limit": int(row["limit"]),
                "deductible": 200,
                "terms": TERMS,
            }
            happened = (anchor + timedelta(days=int(row["day_offset"]))).isoformat()
            out = claim_graph.invoke(
                {
                    "policy": policy,
                    "event": row["event"],
                    "happened": happened,
                    "damage": int(row["damage"]),
                    "description": f"Тестовое событие: {row['event']}",
                }
            )["result"]

            expected_amount = int(row["expected_amount"])
            expected_approved = expected_amount > 0
            clauses_match = "+".join(c["clause"] for c in out["citations"]) == row["expected_clauses"]
            explanation = out.get("explanation", "")
            status_in_text = (
                (money(expected_amount) in explanation)
                if expected_approved
                else ("Отказ" in explanation)
            )

            if (
                out["approved"] == expected_approved
                and out["amount"] == expected_amount
                and clauses_match
                and status_in_text
            ):
                passed += 1

        accuracy = passed / len(rows)
        self.assertGreaterEqual(accuracy, 0.90, f"Точность ниже 90%: {passed}/{len(rows)}")
