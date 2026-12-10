import sqlite3
from pathlib import Path

from langgraph.graph import StateGraph , START , END
from langgraph.checkpoint.sqlite import SqliteSaver
from src.langgraph.state import ClaimState
from src.langgraph.nodes.nodes import load_claim, validate_claim, fetch_policy_and_rules, evalute_coverage , assess_risk_and_fraud , generate_recommendation , human_review_interrupt

builder = StateGraph(ClaimState)

builder.add_node("load_claim" , load_claim)
builder.add_node("validate_claim" , validate_claim)
builder.add_node("fetch_policy_and_rules" , fetch_policy_and_rules)
builder.add_node("evalute_coverage" , evalute_coverage)
builder.add_node("assess_risk_and_fraud" , assess_risk_and_fraud)
builder.add_node("generate_recommendation" , generate_recommendation)
builder.add_node("human_review_interrupt" , human_review_interrupt)


def stop_on_error(state: ClaimState):
    if state.get("error"):
        return END
    return "validate_claim"

builder.add_edge(START , "load_claim")
builder.add_conditional_edges("load_claim", stop_on_error)
builder.add_edge("validate_claim" , "fetch_policy_and_rules")
builder.add_edge("fetch_policy_and_rules" , "evalute_coverage")
builder.add_edge("evalute_coverage" , "assess_risk_and_fraud")
builder.add_edge("assess_risk_and_fraud" , "generate_recommendation")
builder.add_edge("generate_recommendation" , "human_review_interrupt")
builder.add_edge("human_review_interrupt" , END)

BASE_DIR = Path(__file__).resolve().parents[2]
CHECKPOINT_DB = BASE_DIR / "sql_db" / "langgraph_checkpoints.db"
checkpoint_connection = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(checkpoint_connection)

graph = builder.compile(checkpointer=checkpointer)
