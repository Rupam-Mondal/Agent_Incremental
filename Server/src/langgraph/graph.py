from langgraph.graph import StateGraph , START , END
from src.langgraph.state import ClaimState
from src.langgraph.nodes.nodes import load_claim
from src.langgraph.nodes.nodes import validate_claim

builder = StateGraph(ClaimState)

builder.add_node("load_claim" , load_claim)
builder.add_node("validate_claim" , validate_claim)