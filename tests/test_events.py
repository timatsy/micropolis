from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from uuid import uuid4
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from tests.test_policy import issue
from tests.test_products import ApiTestCase

class ClaimFormTestCase(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.vision = self.enterContext(patch("app.agent.graph.analyze_photo", return_value={
            "source": "gigachat", "product": "headphones", "description": "Наушники",
        }))
        image = BytesIO()
        Image.new("RGB", (20, 20), color="blue").save(image, format="PNG")
        self.photo = image.getvalue()

    def submit_claim(self, data, client=None):
        fields = {"product": "headphones", "description": "Описание события", **data}
        return (client or self.client).post("/events/claim", data=fields,
                                            files={"photo": ("demo.png", self.photo, "image/png")})


class ReviewedClaimTestCase(ClaimFormTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch("app.services.claim_service.review_claim", side_effect=lambda policy, claim, image: {
            "event": claim.event, "fact": "", "damage_conflict": False, "product_conflict": False,
        }))


class EventTest(ReviewedClaimTestCase):
    def test_category_events_and_decisions(self):
        cases = [
            ("laptop", "Гаджеты", "breakdown", "wear"),
            ("concert", "Билеты", "cancellation", "missed"),
            ("coffee", "Бытовая техника", "delivery_damage", "wear"),
            ("bicycle", "Спорт", "breakdown", "wear"),
        ]
        options = self.client.get("/options").raise_for_status().json()
        catalog_options = {product["id"]: product["events"] for product in options["products"]}
        self.assertEqual(len(catalog_options), 10)
        removed = {"laptop": {"theft", "drop", "liquid", "loss"}, "concert": {"defect"},
                   "coffee": {"drop", "liquid", "theft", "loss"}, "bicycle": {"theft", "drop", "puncture", "loss"}}
        cases += [(sku, category, "defect", excluded) for sku, category, _, excluded in cases if sku != "concert"]
        for sku, category, covered, excluded in cases:
            with self.subTest(sku=sku):
                product = self.client.get("/products/" + sku).json()
                self.assertEqual(product["category"], category)
                self.client.post("/cart", json={"product_id": sku}).raise_for_status()
                policy = self.client.post("/checkout", json={
                    "product_id": sku, "request_id": str(uuid4())
                }).raise_for_status().json()
                events = self.client.get(f"/policy/{policy['id']}/events").raise_for_status().json()
                details = self.client.get(f"/policy/{policy['id']}/events?include_product=true").raise_for_status().json()
                self.assertEqual(details, {"product": sku, "name": product["name"], "events": events})
                self.assertEqual(product["event_types"], list(events))
                self.assertEqual(catalog_options[sku], events)
                self.assertIn(events[covered].lower(), policy["terms"]["2"])
                self.assertIn(events[excluded].lower(), policy["terms"]["3"])
                self.assertIn("other", events)
                self.assertTrue(removed[sku].isdisjoint(events))
                self.assertNotIn("заводской дефект", policy["terms"]["3"])
                if "wear" in events:
                    self.assertEqual(events["wear"], "Преждевременный износ")
                self.vision.return_value = {"source": "gigachat", "product": sku, "description": product["name"]}
                for event, amount, clause in [(excluded, 0, "3"), (covered, 500, "2")]:
                    decision = self.submit_claim({"product": sku,
                        "policy_id": policy["id"], "date": policy["start"], "event": event, "damage": 500
                    }).raise_for_status().json()
                    self.assertEqual(decision["amount"], amount)
                    self.assertEqual(decision["citations"][0]["text"], policy["terms"][clause])

    def test_decision_feedback_and_policy_isolation(self):
        policy = issue(self.client)
        payload = dict(policy_id=policy["id"], event="loss", date=policy["start"], damage=1800)
        denied = self.submit_claim(payload).json()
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
            self.assertEqual(self.submit_claim(payload, other).status_code, 404)

    def test_parallel_claims_pay_once(self):
        policy = issue(self.client)
        payload = dict(policy_id=policy["id"], event="breakdown", date=policy["start"])
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda damage: self.submit_claim({**payload, "damage": damage}).json(), [1800, 1810]))
        self.assertEqual(sum(r["approved"] for r in outcomes), 1)
        self.assertEqual(self.submit_claim({**payload, "damage": 1800}).json(), outcomes[0])

    def test_scanned_qr_and_multipart_photo(self):
        policy = issue(self.client)
        with patch("app.routers.policy.qr_png", return_value=b"image") as qr:
            self.client.get(policy["qr_url"]).raise_for_status()
            url = qr.call_args.args[0]
        self.assertIn("?policy=" + policy["id"] + "#key=", url)
        case = dict(policy_id=policy["id"], product="headphones", event="breakdown", date=policy["start"],
                    damage="1800", qr_key=url.split("#key=")[1], description="Демо")
        with TestClient(self.server) as visitor:
            event_options = f"/policy/{policy['id']}/events"
            self.assertEqual(visitor.get(event_options).status_code, 404)
            choices = visitor.get(event_options, headers={"X-Claim-Key": case["qr_key"]}).raise_for_status().json()
            self.assertIn("breakdown", choices)
            self.assertNotIn("missed", choices)
            self.assertEqual(visitor.get(policy["docx_url"]).status_code, 404)
            invalid = visitor.post("/events/claim", data=case,
                                   files={"photo": ("fake.jpg", b"text", "image/jpeg")})
            self.assertEqual(invalid.status_code, 422)
            valid = self.submit_claim(case, visitor)
            result = valid.raise_for_status().json()
            self.assertEqual(result["amount"], 1800)
            self.assertEqual(result["image_analysis"]["source"], "gigachat")
            self.vision.assert_called_once()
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
        response = self.submit_claim(dict(
            policy_id=policy["id"], event="breakdown", date=policy["start"], damage=3500
        ))
        decision = response.raise_for_status().json()
        self.assertEqual((decision["approved"], decision["amount"]), (True, 3299))
        self.assertEqual(decision["citations"][-1]["text"], policy["terms"]["4"])

    def test_every_field_is_required_before_analysis(self):
        policy = issue(self.client)
        data = dict(policy_id=policy["id"], product="headphones", event="breakdown",
                    date=policy["start"], damage="1800", description="Не работает наушник")
        files = {"photo": ("demo.png", self.photo, "image/png")}
        for key in data:
            with self.subTest(missing=key):
                incomplete = data.copy()
                del incomplete[key]
                response = self.client.post("/events/claim", data=incomplete, files=files)
                self.assertEqual(response.status_code, 422)
        for changes in ({"description": "   "}, {"product": "tablet"}, {"damage": ""}):
            response = self.client.post("/events/claim", data={**data, **changes}, files=files)
            self.assertEqual(response.status_code, 422)
        empty = {"photo": ("demo.png", b"", "image/png")}
        self.assertEqual(self.client.post("/events/claim", data=data, files=empty).status_code, 422)
        self.assertEqual(self.client.post("/events/claim", data=data).status_code, 422)
        self.assertEqual(self.client.post("/events/claim", json=data).status_code, 422)
        self.vision.assert_not_called()
        self.assertEqual(self.client.get("/metrics").json()["events"], 0)
        self.assertTrue(self.submit_claim(data).raise_for_status().json()["approved"])
