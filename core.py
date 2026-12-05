from datetime import date

CATALOG = {
    "headphones": ("Наушники", 2490),
    "tablet": ("Планшет", 12990),
    "speaker": ("Портативная колонка", 3990),
}
EVENTS = {
    "drop": "Случайное падение",
    "liquid": "Случайный пролив жидкости",
    "theft": "Кража",
    "loss": "Потеря",
    "wear": "Износ",
    "defect": "Заводской дефект",
    "other": "Другое событие",
}
TERMS = {
    "1": "Защита действует с даты оформления по 29-й следующий календарный день включительно.",
    "2": "Покрывается случайное падение или случайный пролив жидкости на указанный в полисе товар.",
    "3": "Кража, потеря, износ, заводской дефект и события вне перечня покрытия исключены.",
    "4": "Выплата равна подтверждённому ущербу в пределах лимита за вычетом 200 ₽. Если результат равен нулю или меньше, выплата не производится.",
    "5": "На один полис предусмотрена одна выплата. После её одобрения защита прекращается.",
}

def money(value):
    return f"{value:,}".replace(",", " ") + " ₽"

def offer(product):
    name, price = CATALOG[product]
    limit = min(price, 10000)
    lines = [
        f"За {money(99)} получаете защиту на 30 дней от случайного падения и пролива жидкости.",
        f"Мы учитываем подтверждённый ущерб в пределах {money(limit)} и вычитаем 200 ₽.",
        "Кража, потеря, износ и заводской дефект исключены.",
    ]
    return dict(name=name, price=price, premium=99, limit=limit, explanation=lines)

def decide(policy, event, happened, damage):
    if event not in EVENTS or type(damage) is not int or damage < 0:
        raise ValueError("Укажите вид события и неотрицательный ущерб в целых рублях.")
    day = date.fromisoformat(happened)
    terms = policy["terms"]
    amount = 0
    if not date.fromisoformat(policy["start"]) <= day <= date.fromisoformat(policy["end"]):
        clause = "1"
    elif policy["paid"]: 
        clause = "5"
    elif event not in ("drop", "liquid"):
        clause = "3"
    else:
        amount = max(0, min(damage, policy["limit"]) - policy["deductible"])
        clause = "4"
    clauses = ["2", "4"] if amount else [clause]
    return dict(approved=bool(amount), amount=amount, citations=[
        dict(clause=key, text=terms[key]) for key in clauses
    ])

