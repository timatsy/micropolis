import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app
from app.models.database import make_engine

class ApiTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        engine = make_engine(Path(directory.name) / "registry.sqlite3")
        self.addCleanup(engine.dispose)
        self.storage = Path(directory.name)
        self.server = create_app(engine, self.storage)
        self.client = TestClient(self.server)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

class ProductsTest(ApiTestCase):
    def test_catalog_cart_and_pages(self):
        products = self.client.get("/products").json()
        self.assertEqual(len(products), 12)
        self.assertEqual({row["category"] for row in products}, {"Гаджеты", "Билеты", "Бытовая техника", "Спорт", "Аренда"})
        self.assertEqual(self.client.get("/products/headphones").json()["price"], 3499)
        for route in ("/", "/ui/cart.html", "/ui/checkout.html", "/ui/claim.html", "/ui/profile.html"):
            self.assertEqual(self.client.get(route).status_code, 200)
        for _ in range(2):
            rows = self.client.post("/cart", json={"product_id": "headphones"}).json()
            self.assertEqual(len(rows), 1)
        self.assertEqual(self.client.delete("/cart/headphones").json(), [])
        self.assertEqual(self.client.get("/cart").json(), [])
