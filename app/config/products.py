CATALOG = {
<<<<<<< HEAD
    "headphones": ("Наушники Bluetooth", 3500, "gadgets"),
    "smartphone": ("Смартфон б/у", 12000, "gadgets"),
    "concert": ("Билет на концерт", 2500, "tickets"),
    "train": ("Билет на поезд", 4200, "tickets"),
    "laptop": ("Ноутбук", 45000, "gadgets"),
    "coffee": ("Кофемашина", 18000, "appliances"),
    "bicycle": ("Велосипед", 25000, "sport"),
    "tablet": ("Планшет", 20000, "gadgets"),
    "train-seat": ("Билет на поезд (плацкарт)", 3100, "tickets"),
    "dryer": ("Фен", 2800, "appliances"),
=======
    "headphones": ("Наушники Bluetooth", 3499, "gadgets"),
    "smartphone": ("Смартфон б/у", 11999, "gadgets"),
    "concert": ("Билет на концерт", 2499, "tickets"),
    "train": ("Билет на поезд", 4199, "tickets"),
    "laptop": ("Ноутбук", 44999, "appliances"),
    "coffee": ("Кофемашина", 17999, "appliances"),
    "bicycle": ("Велосипед", 24999, "sport"),
    "tablet": ("Планшет", 19999, "gadgets"),
    "train-seat": ("Билет на поезд (плацкарт)", 3099, "tickets"),
    "dryer": ("Фен", 2799, "appliances"),
>>>>>>> 16cd7ff74811c2409d1ff0c8de8e0b2db11509f5
}
PLANS = {
    "gadgets": ("Гаджеты", ("breakdown", "defect")),
    "tickets": ("Билеты", ("cancellation",)),
    "appliances": ("Бытовая техника", ("delivery_damage", "defect")),
    "sport": ("Спорт", ("breakdown", "defect")),
}
PREMIUM = 99
LIMIT_REDUCTION = 200
DAYS = 30
EVENTS = {
    "delivery_damage": "Дефект, полученный при доставке",
    "missed": "Опоздание владельца билета",
    "refund": "Добровольный отказ от поездки или посещения",
    "puncture": "Прокол велосипедной шины",
    "drop": "Случайное падение",
    "liquid": "Случайный пролив жидкости",
    "theft": "Кража",
    "loss": "Потеря",
    "wear": "Преждевременный износ",
    "defect": "Заводской дефект",
    "other": "Другое событие",
    "breakdown": "Поломка",
    "cancellation": "Отмена рейса или мероприятия организатором",
}

# Полисы до версии 2.1 использовали общий список в форме обращения.
LEGACY_EVENT_TYPES = ("drop", "liquid", "theft", "loss", "wear", "defect", "other", "breakdown", "cancellation")

# Version 1 receipts and tests retain their original contract wording.
TERMS = {
    "1": "Защита действует с даты оформления по 29-й следующий календарный день включительно.",
    "2": "Покрывается случайное падение или случайный пролив жидкости на указанный в полисе товар.",
    "3": "Кража, потеря, износ, заводской дефект и события вне перечня покрытия исключены.",
    "4": "Выплата равна подтверждённому ущербу в пределах лимита за вычетом 200 ₽. Если результат равен нулю или меньше, выплата не производится.",
    "5": "На один полис предусмотрена одна выплата. После её одобрения защита прекращается.",
}

# Эти события можно заявить, чтобы получить мотивированный отказ.
EXCLUSIONS = {
    "gadgets": ("wear",),
    "tickets": ("missed", "refund", "loss"),
    "appliances": ("breakdown", "wear"),
    "sport": ("wear",),
}

def plan_event_types(plan_id):
    return [*PLANS[plan_id][1], *EXCLUSIONS[plan_id], "other"]

def plan_terms(plan_id):
    events = PLANS[plan_id][1]
    excluded = ", ".join(EVENTS[code].lower() for code in EXCLUSIONS[plan_id])
    coverage = ", ".join(EVENTS[code].lower() for code in events)
    return {
        "1": TERMS["1"],
        "2": f"Покрытие полиса: {coverage}.",
<<<<<<< HEAD
        "3": f"Исключения — {excluded} и любые события вне перечня покрытия.",
        "4": "Выплата равна подтверждённому ущербу в пределах стоимости товара. При нулевом ущербе выплата не производится.",
=======
        "3": "Естественный износ, потеря, заводской дефект и события вне перечня покрытия исключены.",
        "4": f"Выплата равна подтверждённому ущербу в пределах лимита. Лимит равен цене товара за вычетом {LIMIT_REDUCTION} ₽, минимум 0 ₽. При нулевом ущербе выплата не производится.",
>>>>>>> 16cd7ff74811c2409d1ff0c8de8e0b2db11509f5
        "5": TERMS["5"],
    }
