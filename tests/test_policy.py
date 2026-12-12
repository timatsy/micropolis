import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

from app.models.database import initialize, make_engine
from tests.test_products import ApiTestCase

def issue(client):
    client.post("/cart", json={"product_id": "headphones"}).raise_for_status()
    response = client.post("/checkout", json={"product_id": "headphones", "request_id": str(uuid4())})
    response.raise_for_status()
    return response.json()

class PolicyTest(ApiTestCase):
    def test_checkout_and_docx(self):
        offer = self.client.get("/products/headphones").json()
        self.assertEqual(offer["limit"], 3300)
        policy = issue(self.client)
        self.assertEqual(policy["limit"], offer["limit"])
        self.assertEqual(policy["deductible"], 0)
        repeated = self.client.post("/checkout", json={"product_id": "headphones", "request_id": policy["id"]})
        self.assertEqual(policy, repeated.json())
        self.assertEqual(self.client.get("/cart").json(), [])
        self.assertEqual(self.client.get("/policies").json(), [policy])
        with ZipFile(io.BytesIO(self.client.get(policy["docx_url"]).content)) as docx:
            xml = docx.read("word/document.xml").decode()
            self.assertIn(policy["terms"]["3"], xml)
            self.assertIn(policy["id"], xml)
            self.assertIn("3 300 ₽", xml)
        self.assertTrue((self.storage / "policies" / (policy["id"] + ".docx")).exists())
        qr = self.client.get(policy["qr_url"])
        self.assertEqual(qr.headers["content-type"], "image/png")
        self.assertTrue(qr.content.startswith(b"\x89PNG"))
        self.assertNotIn("claim_key", policy)

class MigrationTest(unittest.TestCase):
    def test_legacy_registry_keeps_decision(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "old.sqlite3"
            conn = sqlite3.connect(database)
            try:
                conn.executescript("""
                    CREATE TABLE policies(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, paid INTEGER NOT NULL);
                    CREATE TABLE claims(id TEXT PRIMARY KEY, policy_id TEXT, event TEXT, happened TEXT,
                                        damage INTEGER, result TEXT);
                """)
                conn.execute("INSERT INTO policies VALUES (?, ?, ?)", ("old", "{}", 1))
                conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)",
                             ("claim", "old", "drop", "2026-12-02", 1800, json.dumps({"amount": 1600})))
                conn.commit()
            finally:
                conn.close()
            engine = make_engine(database)
            try:
                initialize(engine)
                initialize(engine)
                with engine.connect() as db:
                    self.assertEqual(db.exec_driver_sql("SELECT id, paid, user_id FROM policies").one(), ("old", 1, None))
                    self.assertEqual(db.exec_driver_sql("SELECT id, damage FROM events").one(), ("claim", 1800))
            finally:
                engine.dispose()
