from io import BytesIO
from docx import Document
from app.config.settings import ROOT
from app.utils.helpers import money

def document(policy):
    doc = Document(ROOT / "templates" / "policy_template.docx")
    for label, value in (
        ("Номер", policy["id"]), ("Товар", policy["name"]),
        ("Период", f'{policy["start"]} — {policy["end"]}'),
        ("Стоимость", money(policy["premium"])), ("Лимит", money(policy["limit"])),
        ("Франшиза", money(policy["deductible"])), ("Версия условий", policy["version"]),
    ):
        doc.add_paragraph(f"{label}: {value}")
    doc.add_heading("Условия", 1)
    for key, value in policy["terms"].items():
        doc.add_paragraph(f"Пункт {key}. {value}")
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
