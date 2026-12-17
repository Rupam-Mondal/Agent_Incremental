import sqlite3
from pathlib import Path

from langgraph.graph import StateGraph , START , END
from langgraph.checkpoint.sqlite import SqliteSaver
from src.langgraph.state import ClaimState
from src.langgraph.nodes.nodes import load_claim, validate_claim, fetch_policy_and_rules, coverage_agent, risk_agent, supervisor, human_review_interrupt

builder = StateGraph(ClaimState)

builder.add_node("load_claim" , load_claim)
builder.add_node("validate_claim" , validate_claim)
builder.add_node("fetch_policy_and_rules" , fetch_policy_and_rules)
builder.add_node("coverage_agent", coverage_agent)
builder.add_node("risk_agent", risk_agent)
builder.add_node("supervisor", supervisor)
builder.add_node("human_review_interrupt" , human_review_interrupt)


def stop_on_error(state: ClaimState):
    if state.get("error"):
        return END
    return "validate_claim"

builder.add_edge(START , "load_claim")
builder.add_conditional_edges("load_claim", stop_on_error)
builder.add_edge("validate_claim" , "fetch_policy_and_rules")
builder.add_edge("fetch_policy_and_rules", "coverage_agent")
builder.add_edge("fetch_policy_and_rules", "risk_agent")

def stop_on_supervisor_error(state: ClaimState):
    if state.get("error"):
        return END
    return "human_review_interrupt"

builder.add_edge(["coverage_agent", "risk_agent"], "supervisor")
builder.add_conditional_edges("supervisor", stop_on_supervisor_error)
builder.add_edge("human_review_interrupt" , END)

BASE_DIR = Path(__file__).resolve().parents[2]
CHECKPOINT_DB = BASE_DIR / "sql_db" / "langgraph_checkpoints.db"
checkpoint_connection = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(checkpoint_connection)

graph = builder.compile(checkpointer=checkpointer)
