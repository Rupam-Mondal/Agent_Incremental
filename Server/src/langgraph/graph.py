from langgraph.graph import StateGraph , START , END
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

builder.add_edges(START , "load_claim")
builder.add_edges("load_claim" , "validate_claim")
builder.add_edges("validate_claim" , "fetch_policy_and_rules")
builder.add_edges("fetch_policy_and_rules" , "evalute_coverage")
builder.add_edges("evalute_coverage" , "assess_risk_and_fraud")
builder.add_edges("assess_risk_and_fraud" , "generate_recommendation")
builder.add_edges("generate_recommendation" , "human_review_interrupt")
builder.add_edges("human_review_interrupt" , END)

graph = builder.compile()