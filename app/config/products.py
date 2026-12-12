CATALOG = {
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
    "scooter-rent": ("Аренда электросамоката (сутки)", 1500, "rental"),
    "camera-rent": ("Аренда экшн-камеры (сутки)", 2500, "rental"),
}

PLANS = {
    "gadgets": ("Гаджеты", ("theft", "breakdown")),
    "tickets": ("Билеты", ("cancellation",)),
    "appliances": ("Бытовая техника", ("drop", "liquid")),
    "sport": ("Спорт", ("theft", "drop")),
    "rental": ("Аренда", ("drop", "breakdown", "third_party")),
}

EVENTS = {
    "drop": "Случайное падение",
    "liquid": "Случайный пролив жидкости",
    "theft": "Кража",
    "loss": "Потеря",
    "wear": "Естественный износ",
    "defect": "Заводской дефект",
    "other": "Другое событие",
    "breakdown": "Поломка",
    "cancellation": "Отмена рейса или мероприятия организатором",
    "third_party": "Причинение вреда имуществу третьих лиц",
}
