import json
import os
from io import BytesIO
from uuid import uuid4

from httpx import ConnectTimeout
from PIL import Image
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_policy import issue
from tests.test_events import ClaimFormTestCase


class ClaimReviewTest(ClaimFormTestCase):
    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.claim_review.authorized_client")
    def test_analysis_and_correction_before_payment(self, factory):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="wear",
                    damage=5000, description="Наушник перестал работать")
        client = factory.return_value
        reply = dict(event="breakdown", fact="Наушник перестал работать",
                     damage_conflict=False, product_conflict=False, amount=999999)
        message = SimpleNamespace(content=json.dumps(reply))
        client.chat.return_value.choices = [SimpleNamespace(message=message)]
        response = self.submit_claim(data)
        self.assertEqual(response.status_code, 422)
        data["event"] = "breakdown"
        result = self.submit_claim(data).raise_for_status().json()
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
    def test_unavailable_model_leaves_claim_unsubmitted(self, factory):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="wear",
                    damage=1200, description="Износ")
        self.assertEqual(self.submit_claim(data).status_code, 503)
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)

    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.claim_review.authorized_client")
    def test_text_conflict_and_unavailable_review_cannot_pay(self, factory):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="breakdown",
                    damage=1200, description="Разбился экран смартфона", analyze=False)
        client = factory.return_value
        reply = dict(event="breakdown", fact="", damage_conflict=False, product_conflict=True)
        client.chat.return_value.choices = [SimpleNamespace(message=SimpleNamespace(content=json.dumps(reply)))]
        response = self.submit_claim(data)
        self.assertEqual(response.status_code, 422)
        self.assertIn(policy["name"], response.json()["detail"])
        client.chat.side_effect = TimeoutError
        self.assertEqual(self.submit_claim(data).status_code, 503)
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)

    @patch("app.services.claim_service.review_claim")
    def test_train_ticket_requires_matching_evidence_before_payment(self, review):
        vision = self.vision
        self.client.post("/cart", json={"product_id": "train-seat"}).raise_for_status()
        policy = self.client.post("/checkout", json={
            "product_id": "train-seat", "request_id": str(uuid4())
        }).raise_for_status().json()
        data = dict(policy_id=policy["id"], date=policy["start"], event="cancellation",
                    damage="1500", product="train-seat", description="Отмена поезда", analyze="false", vision_consent="false")

        def submit(color):
            image = BytesIO()
            Image.new("RGB", (20, 20), color).save(image, format="PNG")
            return self.client.post("/events/claim", data=data,
                                    files={"photo": ("image.png", image.getvalue(), "image/png")})

        vision.return_value = dict(source="gigachat", product="smartphone", description="Разбит телефон")
        mismatch = submit("red")
        self.assertEqual(mismatch.status_code, 422)
        self.assertIn("Смартфон", mismatch.json()["detail"])
        self.assertIn(policy["name"], mismatch.json()["detail"])
        vision.return_value = dict(source="gigachat", product="unknown", description="Размыто")
        self.assertEqual(submit("gray").status_code, 422)
        vision.return_value = None
        self.assertEqual(submit("gray").status_code, 503)
        review.assert_not_called()
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)
        self.assertFalse(list((self.storage / "uploads").glob("*.jpg")))
        vision.return_value = dict(source="gigachat", product="train", description="Билет на поезд")
        review.return_value = dict(event="cancellation", fact="", damage_conflict=False, product_conflict=False)
        result = submit("blue").raise_for_status().json()
        self.assertEqual(result["amount"], 1500)
        self.assertEqual(submit("blue").json(), result)
        self.assertEqual(submit("red").status_code, 409)
        self.assertEqual(self.client.get("/metrics").json()["events"], 1)
        review.assert_called_once()

    @patch("app.services.claim_service.review_claim", return_value={
        "event": "breakdown", "fact": "", "damage_conflict": False, "product_conflict": False,
    })
    def test_explicit_damage_is_compared_even_if_model_misses_discrepancy(self, review):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="breakdown",
                    damage=1800, description="Сумма ущерба — 2 800 ₽.")
        response = self.submit_claim(data)
        self.assertEqual(response.status_code, 422)
        self.assertIn("сумма ущерба", response.json()["detail"])
        data["description"] = "Ущерб составил 1800 рублей. Покупка стоила 3499 рублей."
        self.assertEqual(self.submit_claim(data).raise_for_status().json()["amount"], 1800)

    @patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "fixture"})
    @patch("app.agent.giga_client.sleep")
    @patch("app.agent.giga_client.claim_client")
    def test_network_failure_can_be_resubmitted(self, factory, sleep):
        from app.agent.vision import analyze_photo

        policy = issue(self.client)
        data = dict(policy_id=policy["id"], date=policy["start"], event="breakdown",
                    damage=1200, description="Наушник перестал работать")
        client = factory.return_value
        client.get_token.side_effect = ConnectTimeout("offline")
        self.vision.side_effect = analyze_photo
        response = self.submit_claim(data)
        self.assertEqual(response.status_code, 503)
        self.assertIn("Нет связи с GigaChat", response.json()["detail"])
        self.assertEqual(client.get_token.call_count, 3)
        client.upload_file.assert_not_called()
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)
        self.vision.side_effect = None
        with patch("app.services.claim_service.review_claim", return_value={
            "event": "breakdown", "fact": "", "damage_conflict": False, "product_conflict": False,
        }):
            self.assertTrue(self.submit_claim(data).raise_for_status().json()["approved"])
