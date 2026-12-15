"""Exercise the full claim endpoint for every current scenario, without network calls."""
from cases.run import CASES, inspect, issue_cases, submit
from tests.test_products import ApiTestCase


class ScenarioTest(ApiTestCase):
    def test_current_claims(self):
        self.assertEqual([case["id"] for case in CASES], list(range(1, 41)))
        self.assertEqual(len({case["policy_id"] for case in CASES}), 40)
        policies = issue_cases(self.client, self.server.state.engine)
        for case in CASES:
            with self.subTest(case=case["id"], title=case["title"]):
                response = submit(self.client, case, live=False)
                result = inspect(case, policies[case["id"]], response)
                self.assertTrue(result["matched"], result)
