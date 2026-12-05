from datetime import date
from app.config.products import EVENTS

def decide(policy, event, happened, damage):
    if event not in EVENTS or type(damage) is not int or damage < 0:
        raise ValueError("Укажите вид события и неотрицательный ущерб в целых рублях.")
    day = date.fromisoformat(happened)
    amount = 0
    if not date.fromisoformat(policy["start"]) <= day <= date.fromisoformat(policy["end"]):
        clauses = ["1"]
    elif policy["paid"]:
        clauses = ["5"]
    elif event not in policy.get("coverage", ("drop", "liquid")):
        clauses = ["3"]
    else:
        amount = max(0, min(damage, policy["limit"]) - policy["deductible"])
        clauses = ["2", "4"] if amount else ["4"]
    return dict(approved=bool(amount), amount=amount,
                citations=[dict(clause=k, text=policy["terms"][k]) for k in clauses])
