"""Run from the Micropolis root with python -m tests.claims40.run [--live | --serve]."""
import argparse
import json
import re
import sys
import tempfile
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import create_app
from app.models.database import make_engine
from app.models.policy import Policy
from app.utils.helpers import money

ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
START = date(2026, 11, 15)


def issue_cases(client, engine):
    policies = {}
    with patch("app.services.policy_service.today", return_value=START):
        for case in CASES:
            sku = case["product"]
            client.post("/cart", json={"product_id": sku}).raise_for_status()
            response = client.post("/checkout", json={"product_id": sku, "request_id": case["policy_id"]})
            policy = response.raise_for_status().json()
            assert policy["limit"] == case["limit"] and policy["deductible"] == 0
            assert policy["end"] == "2026-12-14"
            options = client.get(f"/policy/{policy['id']}/events").raise_for_status().json()
            assert options[case["event"]] == case["label"]
            policies[case["id"]] = policy
    # The temporary server is local and allows any local session to try its demo policies.
    with Session(engine) as db:
        for case in CASES:
            row = db.get(Policy, case["policy_id"])
            row.user_id = None
            row.paid = int(case["paid"])
        db.commit()
    return policies


def submit(client, case, live):
    fields = {key: case[key] for key in ("policy_id", "product", "event", "date", "damage", "description")}
    photo = ROOT / "photos" / case["photo"]
    with ExitStack() as stack:
        if not live:
            # Control run: assume the photo and classification are correct.
            # No verdict, amount or clause is passed to the application.
            stack.enter_context(patch("app.agent.graph.analyze_photo", return_value={
                "source": "gigachat", "product": photo.stem, "description": "Тестовое изображение",
            }))
            stack.enter_context(patch("app.services.claim_service.review_claim", return_value={
                "event": fields["event"], "damage_conflict": False, "product_conflict": False, "fact": "",
            }))
        return client.post("/events/claim", data=fields, files={"photo": (photo.name, photo.read_bytes(), "image/jpeg")})


def inspect(case, policy, response):
    result = response.json()
    record = {"id": case["id"], "status": response.status_code}
    if response.status_code != 200:
        return {**record, "matched": False, "error": result.get("detail", "Ошибка запроса")}
    clauses = [item["clause"] for item in result["citations"]]
    quotes_ok = all(item["text"] == policy["terms"][item["clause"]] for item in result["citations"])
    text = result["explanation"]
    reasons = {"1": "вне срока", "3": "не входит", "4": "нулю", "5": "уже была выплата"}
    sentence_count = len(re.split(r"(?<=[.!?])\s+", text.strip()))
    explanation_ok = (
        2 <= sentence_count <= 3 and money(case["damage"]) in text
        and all(re.search(rf"пункт\w* {code}\b", text, re.I) for code in case["clauses"])
        and (money(case["amount"]) in text if case["approved"] else reasons[case["clauses"][0]] in text)
    )
    if case["id"] == 23:
        explanation_ok = explanation_ok and "фыва" not in text and case["date"] in text
    matched = (result["approved"] == case["approved"] and result["amount"] == case["amount"]
               and clauses == case["clauses"] and quotes_ok and explanation_ok)
    return {**record, "matched": bool(matched), "approved": result["approved"], "amount": result["amount"],
            "clauses": clauses, "explanation": text, "quotes_ok": quotes_ok,
            "explanation_ok": bool(explanation_ok), "citations": result["citations"]}


def run(live=False, serve=False, report=None):
    assert [c["id"] for c in CASES] == list(range(1, 41))
    assert len({c["policy_id"] for c in CASES}) == 40
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        storage = Path(folder)
        engine = make_engine(storage / "test.sqlite3")
        stack.callback(engine.dispose)
        app = create_app(engine, storage)
        rows = []
        with TestClient(app) as client:
            policies = issue_cases(client, engine)
            if not serve:
                for case in CASES:
                    response = submit(client, case, live)
                    item = inspect(case, policies[case["id"]], response)
                    rows.append(item)
                    print(case["id"], response.status_code, "OK" if item["matched"] else item.get("error", "MISMATCH"), flush=True)
                    if live and response.status_code == 503 and "Нет связи" in item.get("error", ""):
                        print("Связь с GigaChat недоступна. Остальные сценарии не запускались.")
                        break
        if serve:
            import uvicorn
            uvicorn.run(app, host="127.0.0.1", port=8010)
            return
        total = sum(item["matched"] for item in rows)
        print(f"{'LIVE' if live else 'CONTROL'}: {total}/40, executed {len(rows)}")
        if report:
            Path(report).write_text(json.dumps({"mode": "live" if live else "control", "rows": rows},
                                               ensure_ascii=False, indent=2), encoding="utf-8")
        if total != 40:
            sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="40 заявлений по учебным полисам Micropolis")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Отправить учебные фото и описания в GigaChat")
    mode.add_argument("--serve", action="store_true", help="Открыть изолированный стенд на порту 8010")
    parser.add_argument("--report", help="Сохранить фактические ответы в JSON")
    run(**vars(parser.parse_args()))
