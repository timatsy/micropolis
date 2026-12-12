import json
from sqlalchemy import func, or_, select
from app.models.event import Event
from app.models.metric import Metric
from app.models.policy import Policy
from app.services.claim_service import event_for_user
from app.services.product_service import ensure_user

def summary(db):
    decisions = [json.loads(value) for value in db.scalars(select(Event.result))]
    reviews = list(db.scalars(select(Metric)))
    assessed = [review.verdict_correct for review in reviews if review.verdict_correct is not None]
    return dict(events=len(decisions), payouts=sum(d["approved"] for d in decisions),
                denials_without_citation=sum(not d["approved"] and not d["citations"] for d in decisions),
                feedback_count=len(reviews),
                understanding_percent=round(100 * sum(review.understood for review in reviews) / len(reviews), 1)
                if reviews else None,
                average_score=round(sum(review.score for review in reviews) / len(reviews), 1) if reviews else None,
                verdict_assessments=len(assessed),
                verdict_accuracy=round(100 * sum(assessed) / len(assessed), 1) if assessed else None)

def profile_summary(db, user_id):
    policy_count = db.scalar(select(func.count()).select_from(Policy).where(Policy.user_id == user_id))
    results = db.scalars(
        select(Event.result).join(Policy, Policy.id == Event.policy_id)
        .where(or_(Policy.user_id == user_id, Event.submitted_by == user_id))
    )
    decisions = [json.loads(result) for result in results]
    payouts = [item["amount"] for item in decisions if item["approved"]]
    feedback_count = db.scalar(select(func.count()).select_from(Metric).where(Metric.user_id == user_id))
    return dict(policies=policy_count, events=len(decisions), payouts=len(payouts),
                denials=len(decisions) - len(payouts), payout_total=sum(payouts), feedback_count=feedback_count)


def record(db, user_id, data):
    db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    event_id = str(data.event_id)
    event_for_user(db, event_id, user_id)
    ensure_user(db, user_id)
    row = db.scalar(select(Metric).where(Metric.event_id == event_id, Metric.user_id == user_id))
    if row is None:
        row = Metric(event_id=event_id, user_id=user_id)
        db.add(row)
    row.understood, row.score, row.feedback = data.understood, data.score, data.feedback
    row.verdict_correct = data.verdict_correct
    db.commit()
    return summary(db)
