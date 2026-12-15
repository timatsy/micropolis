import os
from datetime import date, timedelta
from secrets import token_urlsafe
from app.agent.calculator import decide
from app.agent.prompts import coverage_prompt
from app.config.products import DAYS
from app.generators.policy_docx import document
from app.agent.claim_review import explain_claim

def coverage(state):
    result = state["offer"]
    question = state.get("question", "").strip()
    if not question:
        return {"result": result}
    lines = result["explanation"]
    answer = {**result, "answer": " ".join(lines), "source": "Условия полиса"}
    credentials = os.getenv("GIGACHAT_CREDENTIALS") or os.getenv("GIGACHAT_API_KEY")
    if credentials:
        try:
            from langchain_gigachat.chat_models import GigaChat
            options = {"credentials": credentials, "timeout": 8, "max_tokens": 25}
            if os.getenv("GIGACHAT_CA_BUNDLE_FILE"):
                options["ca_bundle_file"] = os.environ["GIGACHAT_CA_BUNDLE_FILE"]
            selected = {"1": 0, "2": 1, "3": 2}.get(
                GigaChat(**options).invoke(coverage_prompt(question)).content.strip()
            )
            if selected is not None:
                answer.update(answer=lines[selected], source="GigaChat")
        except Exception as exc:
            print(f"GigaChat fallback: {type(exc).__name__}", flush=True)
    return {"result": answer}

def calculate(state):
    return {"result": decide(state["policy"], state["event"], state["happened"], state["damage"])}

def describe(state):
    result = state["result"]
    return {"result": {**result, "explanation": explain_claim(state),
                       "analysis_source": "gigachat" if state.get("review") else "rules",
                       "image_analysis": state.get("image_analysis")}}

def prepare_policy(state):
    data = state["result"]
    start = date.fromisoformat(state["start"])
    return {"policy": dict(id=state["request_id"], product=data["id"], name=data["name"],
                           premium=data["premium"], limit=data["limit"], deductible=0,
                           start=start.isoformat(), end=(start + timedelta(days=DAYS - 1)).isoformat(),
                           version="2.3", event_types=data["event_types"], terms=data["terms"], coverage=data["coverage"],
                           explanation=data["explanation"], claim_key=token_urlsafe(24))}

def render_policy(state):
    return {"docx": document(state["policy"])}
