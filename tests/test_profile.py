from fastapi.testclient import TestClient

from tests.test_policy import issue
from tests.test_events import ReviewedClaimTestCase


class ProfileTest(ReviewedClaimTestCase):
    def test_stats_are_personal_and_feedback_links_still_work(self):
        client = self.client
        policy = issue(client)
        event = client.post("/events/claim", json={
            "policy_id": policy["id"], "event": "breakdown", "date": policy["start"], "damage": 1800,
        }).raise_for_status().json()
        client.post("/metrics", json={
            "event_id": event["id"], "understood": True, "score": 5,
        }).raise_for_status()

        self.assertEqual(client.get("/metrics/profile").json(), {
            "policies": 1, "events": 1, "payouts": 1, "denials": 0, "payout_total": 1800, "feedback_count": 1,
        })
        old = client.get("/ui/metrics.html?event=" + event["id"], follow_redirects=False)
        self.assertEqual(old.headers["location"], "/ui/profile.html?event=" + event["id"])

        with TestClient(self.server) as visitor:
            self.assertEqual(set(visitor.get("/metrics/profile").json().values()), {0})
            self.assertEqual(visitor.get("/events/" + event["id"]).status_code, 404)
