import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_policy import issue
from tests.test_products import ApiTestCase


class ClaimReviewTest(ApiTestCase):
    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.claim_review.authorized_client")
    def test_analysis_and_correction_before_payment(self, factory):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="wear",
                    damage=5000, description="Наушник перестал работать", analyze=True)
        client = factory.return_value
        reply = dict(event="breakdown", fact="Наушник перестал работать",
                     damage_conflict=False, amount=999999)
        message = SimpleNamespace(content=json.dumps(reply))
        client.chat.return_value.choices = [SimpleNamespace(message=message)]
        response = self.client.post("/events/claim", json=data)
        self.assertEqual(response.status_code, 422)
        data["event"] = "breakdown"
        result = self.client.post("/events/claim", json=data).raise_for_status().json()
        self.assertEqual(result["analysis_source"], "gigachat")
        self.assertEqual(result["amount"], min(5000, policy["limit"]))
        self.assertIn(reply["fact"], result["explanation"])
        self.assertEqual([x["clause"] for x in result["citations"]], ["2", "4"])
        sent = client.chat.call_args.args[0]["messages"][1]["content"]
        self.assertNotIn(policy["id"], sent)
        self.assertIn(data["description"], sent)
        self.assertIn("5000", sent)

    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.claim_review.authorized_client", side_effect=TimeoutError)
    def test_unavailable_model_keeps_refusal_with_quote(self, factory):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="wear",
                    damage=1200, description="Износ", analyze=True)
        result = self.client.post("/events/claim", json=data).raise_for_status().json()
        self.assertEqual(result["analysis_source"], "rules")
        self.assertEqual(result["amount"], 0)
        self.assertIn("пункту 3", result["explanation"])
        self.assertEqual(result["citations"][0]["text"], policy["terms"]["3"])
