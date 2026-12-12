from typing import TypedDict
from langgraph.graph import END, START, StateGraph
from app.agent.nodes import calculate, coverage, describe, prepare_policy, render_policy
from app.agent.vision import analyze_photo

class OfferState(TypedDict, total=False):
    offer: dict
    question: str
    result: dict

class PolicyState(OfferState, total=False):
    request_id: str
    start: str
    holder: dict
    policy: dict
    docx: bytes


class ClaimState(TypedDict, total=False):
    policy: dict
    event: str
    happened: str
    damage: int
    description: str
    image_analysis: dict | None
    result: dict


class PhotoState(TypedDict, total=False):
    photo: bytes
    consent: bool
    image_analysis: dict | None

offers = StateGraph(OfferState)
offers.add_node("explain_coverage", coverage)
offers.add_edge(START, "explain_coverage")
offers.add_edge("explain_coverage", END)
offer_graph = offers.compile()

policies = StateGraph(PolicyState)
policies.add_node("explain_coverage", coverage)
policies.add_node("calculate_premium", prepare_policy)
policies.add_node("generate_docx", render_policy)
policies.add_edge(START, "explain_coverage")
policies.add_edge("explain_coverage", "calculate_premium")
policies.add_edge("calculate_premium", "generate_docx")
policies.add_edge("generate_docx", END)
policy_graph = policies.compile()

def analyze(state):
    return {"image_analysis": analyze_photo(state["photo"], state["consent"])}

photos = StateGraph(PhotoState)
photos.add_node("analyze_photo", analyze)
photos.add_edge(START, "analyze_photo")
photos.add_edge("analyze_photo", END)
photo_graph = photos.compile()

claims = StateGraph(ClaimState)
claims.add_node("calculate_decision", calculate)
claims.add_node("explain_decision", describe)
claims.add_edge(START, "calculate_decision")
claims.add_edge("calculate_decision", "explain_decision")
claims.add_edge("explain_decision", END)
claim_graph = claims.compile()
