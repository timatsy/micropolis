from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from tests.test_policy import issue
from tests.test_products import ApiTestCase

class EventTest(ApiTestCase):
    def test_decision_feedback_and_policy_isolation(self):
        policy = issue(self.client)
        payload = dict(policy_id=policy["id"], event="loss", date=policy["start"], damage=1800)
        denied = self.client.post("/events/claim", json=payload).json()
        self.assertEqual(denied["amount"], 0)
        self.assertEqual(denied["citations"][0]["clause"], "3")
        self.assertEqual(self.client.get("/events/" + denied["id"]).json(), denied)
        for score in [4, 5]:
            metrics = self.client.post("/metrics", json=dict(event_id=denied["id"], understood=True,
                                                               score=score, verdict_correct=True)).json()
            self.assertEqual(metrics["feedback_count"], 1)
        self.assertEqual(metrics["understanding_percent"], 100)
        self.assertEqual(metrics["verdict_accuracy"], 100)
        with TestClient(self.server) as other:
            self.assertEqual(other.get(policy["docx_url"]).status_code, 404)
            self.assertEqual(other.post("/events/claim", json=payload).status_code, 404)

    def test_parallel_claims_pay_once(self):
        policy = issue(self.client)
        payload = dict(policy_id=policy["id"], event="breakdown", date=policy["start"])
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda damage: self.client.post("/events/claim",
                                 json={**payload, "damage": damage}).json(), [1800, 1810]))
        self.assertEqual(sum(r["approved"] for r in outcomes), 1)
        self.assertEqual(self.client.post("/events/claim", json={**payload, "damage": 1800}).json(), outcomes[0])

    def test_scanned_qr_and_multipart_photo(self):
        policy = issue(self.client)
        photo = BytesIO()
        Image.new("RGB", (20, 20), color="blue").save(photo, format="PNG")
        with patch("app.routers.policy.qr_png", return_value=b"image") as qr:
            self.client.get(policy["qr_url"]).raise_for_status()
            url = qr.call_args.args[0]
        self.assertIn("?policy=" + policy["id"] + "#key=", url)
        case = dict(policy_id=policy["id"], event="breakdown", date=policy["start"],
                    damage="1800", qr_key=url.split("#key=")[1], description="Демо")
        with TestClient(self.server) as visitor:
            self.assertEqual(visitor.get(policy["docx_url"]).status_code, 404)
            invalid = visitor.post("/events/claim", data=case,
                                   files={"photo": ("fake.jpg", b"text", "image/jpeg")})
            self.assertEqual(invalid.status_code, 422)
            valid = visitor.post("/events/claim", data=case,
                                 files={"photo": ("demo.png", photo.getvalue(), "image/png")})
            result = valid.raise_for_status().json()
            self.assertEqual(result["amount"], 1800)
            self.assertEqual(result["image_analysis"]["source"], "demo")
            stored = self.storage / "uploads" / (result["id"] + ".jpg")
            self.assertEqual(stored.read_bytes()[:2], b"\xff\xd8")
            self.assertEqual(visitor.get("/events/" + result["id"]).status_code, 200)

    def test_rejects_oversized_photo_before_saving(self):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], event="theft", date=policy["start"], damage="1800")
        result = self.client.post("/events/claim", data=data,
                                  files={"photo": ("large.jpg", b"x" * (5 * 1024 * 1024 + 1), "image/jpeg")})
        self.assertEqual(result.status_code, 413)
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)

    def test_damage_above_limit_caps_payout_without_second_deduction(self):
        policy = issue(self.client)
        response = self.client.post("/events/claim", json=dict(
            policy_id=policy["id"], event="breakdown", date=policy["start"], damage=3500
        ))
        decision = response.raise_for_status().json()
        self.assertEqual((decision["approved"], decision["amount"]), (True, 3300))
        self.assertEqual(decision["citations"][-1]["text"], policy["terms"]["4"])
