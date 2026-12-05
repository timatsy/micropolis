import io
import json
import os
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import UUID, uuid4

from agent import explain, evaluate
from core import CATALOG, EVENTS, TERMS, money, offer

ROOT = Path(__file__).resolve().parent
DATABASE = os.getenv("DEMO_DATABASE") or ROOT / "registry.sqlite3" 

def today():
    return datetime.now(timezone(timedelta(hours=5))).date()

def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db

def init():
    with closing(connect()) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS policies (
          id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, paid INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS claims (
          id TEXT PRIMARY KEY, policy_id TEXT NOT NULL REFERENCES policies(id),
          event TEXT NOT NULL, happened TEXT NOT NULL, damage INTEGER NOT NULL,
          result TEXT NOT NULL
        );
        """)

def read_policy(db, policy_id):
    row = db.execute("SELECT * FROM policies WHERE id = ?", (policy_id,)).fetchone()
    if row is None:
        raise LookupError("Полис с таким номером не найден.")
    return {**json.loads(row["snapshot"]), "paid": bool(row["paid"])}

def issue(product, policy_id):
    if not isinstance(policy_id, str) or str(UUID(policy_id)) != policy_id:
        raise ValueError("Неверный идентификатор оформления.")
    data = offer(product)
    start = today()
    snapshot = dict(id=policy_id, product=product, name=data["name"], premium=data["premium"],
                    limit=data["limit"], deductible=200, start=start.isoformat(),
                    end=(start + timedelta(days=29)).isoformat(), version="1.0", terms=TERMS)
    with closing(connect()) as db, db:
        db.execute("INSERT OR IGNORE INTO policies (id, snapshot) VALUES (?, ?)",
                   (policy_id, json.dumps(snapshot, ensure_ascii=False)))
        saved = read_policy(db, policy_id)
        if saved["product"] != product:
            raise ValueError("Этот номер уже относится к другому товару.")
        return saved

def claim(data):
    policy_id, event, happened, damage = (data[key] for key in ("policy", "event", "date", "damage"))
    if date.fromisoformat(happened) > today():
        raise ValueError("Введите дату уже произошедшего события.")
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        policy = read_policy(db, policy_id)
        old = db.execute("""SELECT id, result FROM claims WHERE policy_id = ?
                          AND event = ? AND happened = ? AND damage = ?""",
                         (policy_id, event, happened, damage)).fetchone()
        result = evaluate(policy, event, happened, damage)
        if old:
            return dict(id=old["id"], **json.loads(old["result"]))
        claim_id = str(uuid4())
        db.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)",
                   (claim_id, policy_id, event, happened, damage,
                    json.dumps(result, ensure_ascii=False)))
        if result["approved"]:
            db.execute("UPDATE policies SET paid = 1 WHERE id = ?", (policy_id,))
        return dict(id=claim_id, **result)

def document(policy):
    from docx import Document
    doc = Document()
    doc.add_heading("Учебный микрополис", 0)
    doc.add_paragraph("Демонстрационный документ. Покупки и выплаты условные.")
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
    result = io.BytesIO()
    doc.save(result)
    return result.getvalue()

class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, content, mime, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(content)

    def json(self, data, status=200):
        self.send_data(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        try:
            if self.path == "/":
                self.send_data(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/catalog":
                self.json(dict(products={key: offer(key) for key in CATALOG}, events=EVENTS,
                               terms=TERMS, today=today().isoformat()))
            elif self.path.startswith("/api/policy/"):
                parts = self.path.split("/")
                if len(parts) != 4:
                    raise LookupError("Страница не найдена.")
                policy_id = parts[3].removesuffix(".docx")
                with closing(connect()) as db:
                    policy = read_policy(db, policy_id)
                if parts[3].endswith(".docx"):
                    self.send_data(200, document(policy),
                                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                   f"policy-{policy_id}.docx")
                else:
                    self.json(policy)
            else:
                raise LookupError("Страница не найдена.")
        except LookupError as exc:
            self.json({"error": str(exc)}, 404)
        except ImportError:
            self.json({"error": "Для скачивания полиса установите python-docx."}, 503)

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 8192:
                raise ValueError("Некорректный размер запроса.")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Ожидается объект JSON.")
            if self.path == "/api/offer":
                self.json(explain(data["product"], data.get("question", "")))
            elif self.path == "/api/issue":
                self.json(issue(data["product"], data["id"]))
            elif self.path == "/api/claim":
                self.json(claim(data))
            else:
                self.json({"error": "Страница не найдена."}, 404)
        except KeyError:
            self.json({"error": "Проверьте товар и обязательные поля формы."}, 400)
        except LookupError as exc:
            self.json({"error": str(exc)}, 404)
        except (ValueError, TypeError, AttributeError, OverflowError) as exc:
            self.json({"error": str(exc) if type(exc) is ValueError else "Проверьте данные формы."}, 400)

if __name__ == "__main__":
    init()
    port = int(os.getenv("DEMO_PORT", "8000"))
    print(f"Демо-магазин: http://127.0.0.1:{port}", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.serve_forever()

