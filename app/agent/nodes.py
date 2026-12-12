import os
from datetime import date, timedelta
from secrets import token_urlsafe

from app.agent.calculator import decide
from app.agent.prompts import (
    coverage_prompt,
    offer_explanation_prompt,
    verdict_explanation_prompt,
)
from app.config.products import DAYS, EVENTS
from app.generators.policy_docx import document
from app.utils.helpers import money


def _call_gigachat(prompt: str, max_tokens: int = 250, temperature: float = 0.1) -> str | None:
    """Единая точка вызова GigaChat с безопасным fallback при отсутствии ключа или сбое."""
    credentials = os.getenv("GIGACHAT_CREDENTIALS") or os.getenv("GIGACHAT_API_KEY")
    if not credentials:
        return None
    try:
        from langchain_gigachat.chat_models import GigaChat

        options = {
            "credentials": credentials,
            "timeout": 10,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if os.getenv("GIGACHAT_CA_BUNDLE_FILE"):
            options["ca_bundle_file"] = os.environ["GIGACHAT_CA_BUNDLE_FILE"]
        if os.getenv("GIGACHAT_SCOPE"):
            options["scope"] = os.environ["GIGACHAT_SCOPE"]

        return GigaChat(**options).invoke(prompt).content.strip()
    except Exception as exc:
        print(f"GigaChat fallback: {type(exc).__name__}", flush=True)
        return None


def _offline_select_clause(question: str) -> int | None:
    q = question.lower()
    if any(word in q for word in ("потер", "укра", "краж", "износ", "брак", "дефект", "исключ", "не покры")):
        return 2
    if any(word in q for word in ("сколько", "сумм", "лимит", "выплат", "ущерб", "денег", "расч")):
        return 1
    if any(word in q for word in ("срок", "дней", "сколько действ", "что покры", "риск", "паден", "полом")):
        return 0
    return None


def coverage(state):
    result = state["offer"]
    question = state.get("question", "").strip()

    # Сценарий 1 (G2): Генерация 3 простых предложений при открытии карточки товара
    if not question:
        covered = ", ".join(EVENTS[key].lower() for key in result.get("coverage", ()))
        prompt = offer_explanation_prompt(
            name=result["name"],
            price=result["price"],
            premium=result["premium"],
            days=DAYS,
            covered=covered,
            limit=result["limit"],
            exclusions=result["terms"]["3"],
        )
        llm_text = _call_gigachat(prompt, max_tokens=250, temperature=0.2)
        if llm_text:
            lines = [line.strip() for line in llm_text.splitlines() if line.strip()]
            if len(lines) == 3:
                return {"result": {**result, "explanation": lines}}
        return {"result": result}

    # Сценарий 2: Ответ на вопрос покупателя по 3 пунктам оффера
    lines = result["explanation"]
    offline_idx = _offline_select_clause(question)
    default_answer = lines[offline_idx] if offline_idx is not None else " ".join(lines)
    answer = {**result, "answer": default_answer, "source": "Условия полиса"}

    raw_choice = _call_gigachat(coverage_prompt(question), max_tokens=25, temperature=0.0)
    selected = {"1": 0, "2": 1, "3": 2}.get(raw_choice) if raw_choice else None
    if selected is not None:
        answer.update(answer=lines[selected], source="GigaChat")

    return {"result": answer}


def calculate(state):
    return {"result": decide(state["policy"], state["event"], state["happened"], state["damage"])}


def describe(state):
    result = state["result"]
    approved = result["approved"]
    amount_text = money(result["amount"])
    citations = result["citations"]

    # Лаконичный fallback без дублирования полного текста цитат (он выводится в блоке citations)
    clause_nums = ", ".join(c["clause"] for c in citations)
    if approved:
        fallback_explanation = (
            f"Выплата: {amount_text}. Событие входит в покрытие полиса, расчёт выполнен по пунктам {clause_nums} договора."
        )
    else:
        fallback_explanation = f"Отказ. Событие не подлежит возмещению согласно пункту {clause_nums} договора."

    # Сценарий G3: Генерация объяснения вердикта через GigaChat с сохранением точной цитаты
    prompt = verdict_explanation_prompt(
        approved=approved,
        amount_text=amount_text,
        event_name=EVENTS.get(state.get("event", ""), state.get("event", "")),
        user_description=state.get("description", ""),
        citations=citations,
    )
    llm_text = _call_gigachat(prompt, max_tokens=280, temperature=0.1)

    if llm_text and all(c["text"] in llm_text for c in citations):
        if (approved and amount_text in llm_text) or (not approved and "Отказ" in llm_text):
            explanation = llm_text
        else:
            explanation = fallback_explanation
    else:
        explanation = fallback_explanation

    return {
        "result": {
            **result,
            "explanation": explanation,
            "image_analysis": state.get("image_analysis"),
        }
    }


def prepare_policy(state):
    data = state["result"]
    start = date.fromisoformat(state["start"])
    return {
        "policy": dict(
            id=state["request_id"],
            product=data["id"],
            name=data["name"],
            premium=data["premium"],
            limit=data["limit"],
            deductible=0,
            start=start.isoformat(),
            end=(start + timedelta(days=DAYS - 1)).isoformat(),
            version="2.2",
            terms=data["terms"],
            coverage=data["coverage"],
            explanation=data["explanation"],
            holder=state.get("holder", {}),
            claim_key=token_urlsafe(24),
        )
    }


def render_policy(state):
    return {"docx": document(state["policy"])}
