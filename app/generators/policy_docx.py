from io import BytesIO
from docx import Document
from app.config.settings import ROOT
from app.utils.helpers import money

def document(policy):
    doc = Document(ROOT / "templates" / "policy_template.docx")
    holder = policy.get("holder") or {}

    doc.add_paragraph(f"Номер полиса: {policy['id']}")
    doc.add_paragraph(f"Версия условий: {policy.get('version', '2.2')}")

    doc.add_heading("1. Данные страхователя", level=2)
    doc.add_paragraph(f"Страхователь: {holder.get('name', 'Гость (неавторизованный пользователь)')}")
    doc.add_paragraph(f"Контактный email: {holder.get('email', 'Не указан')}")

    doc.add_heading("2. Объект страхования и период действия", level=2)
    doc.add_paragraph(f"Объект страхования: {policy['name']}")
    doc.add_paragraph(f"Срок действия: с {policy['start']} по {policy['end']} включительно")

    doc.add_heading("3. Покрытие и лимиты", level=2)
    doc.add_paragraph(f"Стоимость полиса (страховая премия): {money(policy['premium'])}")
    doc.add_paragraph(f"Страховой лимит: {money(policy['limit'])}")
    doc.add_paragraph(f"Франшиза: {money(policy.get('deductible', 0))}")
    doc.add_paragraph(f"Покрываемые риски: {policy['terms']['2']}")

    doc.add_heading("4. Исключения из покрытия", level=2)
    doc.add_paragraph(policy["terms"]["3"])

    doc.add_heading("5. Порядок расчёта и выплаты", level=2)
    for key in ("1", "4", "5"):
        doc.add_paragraph(f"Пункт {key}. {policy['terms'][key]}")

    doc.add_heading("6. Контакты для заявления о страховом случае", level=2)
    doc.add_paragraph("Подача заявления онлайн: через личный кабинет или по QR-коду полиса")
    doc.add_paragraph("Служба поддержки: support@campus-market.ru | Телефон: +7 (800) 000-00-00")

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
