from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.account import Account
from app.services.account_service import BROWSER_COOKIE
from tests.test_policy import issue
from tests.test_products import ApiTestCase


class AccountTest(ApiTestCase):
    def test_registration_keeps_cart_and_policy_and_allows_login(self):
        client = self.client
        policy = issue(client)
        client.post("/cart", json={"product_id": "tablet"}).raise_for_status()
        guest_token = client.cookies.get(BROWSER_COOKIE)
        credentials = {"email": " Student@example.test ", "password": "demo-password"}
        result = client.post("/auth/register", json={"name": "Студент", **credentials})
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["account"]["email"], "student@example.test")
        self.assertIn("HttpOnly", result.headers.get("set-cookie", ""))
        self.assertEqual(client.get("/cart").json()[0]["id"], "tablet")
        self.assertEqual(client.get("/policies").json()[0]["id"], policy["id"])

        with Session(self.server.state.engine) as db:
            account = db.get(Account, guest_token)
            self.assertNotEqual(account.password_hash, credentials["password"].encode())

        with TestClient(self.server) as visitor:
            visitor.cookies.set(BROWSER_COOKIE, guest_token)
            self.assertEqual(visitor.get("/policies").json(), [])
            invalid = visitor.post("/auth/login", json={**credentials, "password": "wrong-password"})
            self.assertEqual(invalid.status_code, 401)
            duplicate = visitor.post("/auth/register", json={"name": "Другой", **credentials})
            self.assertEqual(duplicate.status_code, 409)
            visitor.post("/auth/login", json=credentials).raise_for_status()
            self.assertEqual(visitor.get("/policies").json()[0]["id"], policy["id"])
            visitor.post("/auth/logout").raise_for_status()
            self.assertIsNone(visitor.get("/auth/me").json()["account"])
            self.assertEqual(visitor.get("/policies").json(), [])
