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


def _analyze_photo_node(state):
    return {"image_analysis": analyze_photo(state["photo"], state.get("consent", False))}


def build_offer_graph():
    graph = StateGraph(OfferState)
    graph.add_node("coverage", coverage)
    graph.add_edge(START, "coverage")
    graph.add_edge("coverage", END)
    return graph.compile()


def build_policy_graph():
    graph = StateGraph(PolicyState)
    graph.add_node("coverage", coverage)
    graph.add_node("prepare_policy", prepare_policy)
    graph.add_node("render_policy", render_policy)
    graph.add_edge(START, "coverage")
    graph.add_edge("coverage", "prepare_policy")
    graph.add_edge("prepare_policy", "render_policy")
    graph.add_edge("render_policy", END)
    return graph.compile()


def build_claim_graph():
    graph = StateGraph(ClaimState)
    graph.add_node("calculate", calculate)
    graph.add_node("describe", describe)
    graph.add_edge(START, "calculate")
    graph.add_edge("calculate", "describe")
    graph.add_edge("describe", END)
    return graph.compile()


def build_photo_graph():
    graph = StateGraph(PhotoState)
    graph.add_node("analyze_photo", _analyze_photo_node)
    graph.add_edge(START, "analyze_photo")
    graph.add_edge("analyze_photo", END)
    return graph.compile()


offer_graph = build_offer_graph()
policy_graph = build_policy_graph()
claim_graph = build_claim_graph()
photo_graph = build_photo_graph()
