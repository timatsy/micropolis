import os
from unittest.mock import patch
from tests.test_products import ApiTestCase

class ExplanationTest(ApiTestCase):
    def test_offer_explains_terms_without_credentials(self):
        with patch.dict(os.environ, {"GIGACHAT_CREDENTIALS": "", "GIGACHAT_API_KEY": ""}):
            offer = self.client.get("/products/headphones").json()
            self.assertEqual(len(offer["explanation"]), 3)
            reply = self.client.post("/products/headphones/explain",
                                     json={"question": "Покрывает ли кражу?"}).json()
            self.assertEqual(reply["answer"], " ".join(offer["explanation"]))
