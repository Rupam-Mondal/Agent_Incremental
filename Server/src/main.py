from datetime import date

import os
import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI , Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal

from src.rag.Retrieval.ask_llm import ask_llm
from src.config.db_config import Base, engine , get_db
from src.schemas.schema import User
from src.memory.memory import append_exchange, get_chat
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session
from src.auth.auth import create_user
from src.claim.claim import (
    create_claim,
    get_claim_details,
    get_all_claims,
    get_claims_by_status,
    update_claim_status,
    update_officer_message,
    save_claim_review,
)
from src.pydantic_schemas.models import ChatRequest , ClaimRequest , UserRequest, AdminDecisionRequest, OfficerMessageRequest
from src.langgraph.graph import graph
from langgraph.types import Command
from src.tools.tools import calculate_repair_price


Base.metadata.create_all(bind=engine)


def add_claim_user_id_column():
    columns = {column["name"] for column in inspect(engine).get_columns("claims")}
    if "user_id" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE claims ADD COLUMN user_id VARCHAR(100) NOT NULL DEFAULT 'unassigned'")
            )


add_claim_user_id_column()


def add_claim_message_columns():
    columns = {column["name"] for column in inspect(engine).get_columns("claims")}
    with engine.begin() as connection:
        if "officer_message" not in columns:
            connection.execute(text("ALTER TABLE claims ADD COLUMN officer_message VARCHAR(500)"))
        if "reviewer_message" not in columns:
            connection.execute(text("ALTER TABLE claims ADD COLUMN reviewer_message VARCHAR(500)"))


add_claim_message_columns()



app = FastAPI()

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:8501").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_claim_thread_config(claim_id: str):
    return {"configurable": {"thread_id": f"claim:{claim_id}"}}


def get_review_payload(state: dict):
    return {
        "claim_id": state.get("claim_id"),
        "claim_details": state.get("claim_details"),
        "coverage_result": state.get("coverage_result"),
        "coverage_agent_result": state.get("coverage_agent_result"),
        "risk_agent_result": state.get("risk_agent_result"),
        "risk_flags": state.get("risk_flags", []),
        "agent_recommendation": state.get("agent_recommendation"),
        "agent_reason": state.get("agent_reason"),
        "agent_confidence": state.get("agent_confidence"),
        "allowed_decisions": ["approve", "reject"],
    }


# class ChatRequest(BaseModel):
#     user_id: str
#     question: str
#     filter: Literal["similarity", "keyword", "hybrid"] = "similarity"

# class UserRequest(BaseModel):
#     user_id: str


# class ClaimRequest(BaseModel):
#     claim_id: str
#     policy_number: str
#     incident_date: date
#     claim_status: str
#     vehicle_type: str
#     damage_type: str
#     severity: str
#     reported_description: str
#     estimated_damage_amount: float
#     assigned_team: str


# Answer a user's question using chat history, document retrieval, and available tools.
@app.post("/chat")
def chat(request: ChatRequest):
    try:
        chat_history = get_chat(request.user_id)
        if chat_history is None:
            return {"success": False, "data": "User not found"}

        response = ask_llm(request.question, request.filter, chat_history)
        if not append_exchange(request.user_id, request.question, response):
            return {"success": False, "data": "User not found"}
        return {"success": True, "data": response}
    except Exception as error:
        return {"success": False, "data": str(error)}
    
# Create a user record or return the existing user for this user ID.
@app.post("/auth/user")
def user_register(request:UserRequest , db: Session = Depends(get_db)):
    userid = request.user_id
    user = create_user(db, userid)
    if not user:
        return {
            "message":"Something went wrong",
            "success":False
        }
    return {
        "message":"user is registered successfully",
        "success":True,
        "data":user
    }


# Create a claim request for an existing user with initial status 'request'.
@app.post("/register")
def register_claim(request: ClaimRequest, db: Session = Depends(get_db)):
    if not db.get(User, request.user_id):
        raise HTTPException(status_code=404, detail="User not found. Register the user ID first")

    policies_path = Path(__file__).resolve().parents[1] / "data" / "rules" / "policies.json"
    policies = json.loads(policies_path.read_text(encoding="utf-8"))
    policy_number = request.policy_number.strip().upper()
    if not any(item["policy_number"].upper() == policy_number for item in policies):
        raise HTTPException(status_code=422, detail="Policy number not found. Check the number and try again.")

    estimate_result = calculate_repair_price.invoke({
        "damage_type": request.damage_type,
        "vehicle_type": request.vehicle_type,
        "severity": request.severity,
    })
    try:
        estimate = json.loads(estimate_result)
        amount = estimate["estimated_repair_price"]
    except (TypeError, KeyError, json.JSONDecodeError):
        raise HTTPException(status_code=422, detail="Could not calculate an estimate. Check vehicle type, damage type, and severity.")
    if estimate.get("success") is False:
        raise HTTPException(status_code=422, detail="Could not calculate an estimate. Check vehicle type, damage type, and severity.")

    claim_data = request.model_dump()
    claim_data["policy_number"] = policy_number
    claim_data["claim_id"] = str(uuid4())
    claim_data["estimated_damage_amount"] = amount
    claim_data["claim_status"] = "request"
    claim = create_claim(db, claim_data)
    return {
        "success": True,
        "data": {
            "user_id": claim.user_id,
            "claim_id": claim.claim_id,
            "policy_number": claim.policy_number,
            "incident_date": claim.incident_date,
            "claim_status": claim.claim_status,
            "vehicle_type": claim.vehicle_type,
            "damage_type": claim.damage_type,
            "severity": claim.severity,
            "reported_description": claim.reported_description,
            "estimated_damage_amount": claim.estimated_damage_amount,
            "estimate_note": estimate.get("note"),
            "assigned_team": claim.assigned_team,
            "officer_message": claim.officer_message,
            "reviewer_message": claim.reviewer_message,
        }
    }


# Fetch one claim and its current status by claim ID.
@app.get("/get/{claim_id}")
def get_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    return {
        "success": True,
        "data": {
            "user_id": claim.user_id,
            "claim_id": claim.claim_id,
            "policy_number": claim.policy_number,
            "incident_date": claim.incident_date,
            "claim_status": claim.claim_status,
            "vehicle_type": claim.vehicle_type,
            "damage_type": claim.damage_type,
            "severity": claim.severity,
            "reported_description": claim.reported_description,
            "estimated_damage_amount": claim.estimated_damage_amount,
            "assigned_team": claim.assigned_team,
            "officer_message": claim.officer_message,
            "reviewer_message": claim.reviewer_message,
        }
    }

# Return all claims stored in the application database.
@app.get("/claim/all")
def fetch_claims(db: Session = Depends(get_db)):
    data = get_all_claims(db)
    if not data:
        return {
            "message":"There are no claims, registered in database",
            "success":False
        }
    return {
        "message":"Claims are fetched successfully",
        "success":True,
        "data":data
    }


# Return the claims shown in the claim officer's inbox.
@app.get("/officer/claims")
def officer_claims(db: Session = Depends(get_db)):
    return {"success": True, "data": get_all_claims(db)}



# Register a requested claim so it can enter assessment.
@app.post("/officer/claim/{claim_id}/register")
def officer_register_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.claim_status not in {"request", "pending"}:
        raise HTTPException(status_code=409, detail="Only requested claims can be registered")

    claim = update_claim_status(db, claim_id, "registered")
    return {"success": True, "data": claim}


@app.post("/officer/claim/{claim_id}/reject")
def officer_reject_claim(
    claim_id: str,
    request: OfficerMessageRequest,
    db: Session = Depends(get_db),
):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.claim_status not in {"request", "pending"}:
        raise HTTPException(status_code=409, detail="Only requested claims can be rejected")

    message = request.officer_message.strip() or (claim.officer_message or "").strip()
    if not message:
        raise HTTPException(status_code=422, detail="Add a short message explaining the rejection first")

    claim = update_officer_message(db, claim_id, message)
    claim = update_claim_status(db, claim_id, "rejected")
    return {"success": True, "data": claim}


@app.post("/officer/claim/{claim_id}/message")
def officer_claim_message(
    claim_id: str,
    request: OfficerMessageRequest,
    db: Session = Depends(get_db),
):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    message = request.officer_message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Enter a short message before saving")
    claim = update_officer_message(db, claim_id, message)
    return {"success": True, "data": claim}


# List claims currently waiting for an administrator's review.
@app.get("/admin/claims/pending")
def admin_pending_claims(db: Session = Depends(get_db)):
    return {"success": True, "data": get_claims_by_status(db, "under_review")}


# Return the saved assessment for a claim paused for admin review.
@app.get("/admin/claim/{claim_id}/review")
def admin_claim_review(claim_id: str, db: Session = Depends(get_db)):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.claim_status != "under_review":
        raise HTTPException(status_code=409, detail="Claim is not awaiting admin review")

    saved_state = graph.get_state(get_claim_thread_config(claim_id))
    if not saved_state.values or not saved_state.next:
        raise HTTPException(status_code=409, detail="Claim assessment is not ready for admin review")
    return {
        "success": True,
        "status": "pending_admin_approval",
        "data": get_review_payload(saved_state.values),
    }

# Start or retrieve the LangGraph assessment for a registered claim.
@app.post("/process/claim/{claim_id}")
def process_claim(claim_id, db: Session = Depends(get_db)):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if claim.claim_status not in {"registered", "under_review"}:
        raise HTTPException(status_code=409, detail="Claim must be registered by an officer before review")

    config = get_claim_thread_config(claim_id)
    saved_state = graph.get_state(config)

    if saved_state.values:
        if saved_state.next:
            update_claim_status(db, claim_id, "under_review")
            return {
                "success": True,
                "status": "pending_admin_approval",
                "data": get_review_payload(saved_state.values),
            }
        if saved_state.values.get("final_decision"):
            return {
                "success": True,
                "status": "completed",
                "data": saved_state.values,
            }

    graph.invoke({"claim_id": claim_id}, config)
    saved_state = graph.get_state(config)

    if saved_state.values.get("error"):
        raise HTTPException(status_code=503, detail=saved_state.values["error"])

    if saved_state.next:
        update_claim_status(db, claim_id, "under_review")

    return {
        "success": True,
        "status": "pending_admin_approval",
        "data": get_review_payload(saved_state.values),
    }


# Resume the paused workflow with the admin decision and save the final review.
@app.post("/admin/claim/{claim_id}")
def admin_claim_decision(
    claim_id: str,
    request: AdminDecisionRequest,
    db: Session = Depends(get_db),
):
    config = get_claim_thread_config(claim_id)
    saved_state = graph.get_state(config)

    if not saved_state.values:
        raise HTTPException(status_code=404, detail="Claim workflow was not started")

    if saved_state.values.get("final_decision"):
        raise HTTPException(status_code=409, detail="Claim already has an admin decision")

    if not saved_state.next:
        raise HTTPException(status_code=400, detail="Claim workflow is not waiting for admin approval")

    reviewer_message = request.reviewer_message.strip()
    if not reviewer_message:
        raise HTTPException(status_code=422, detail="Add a short message explaining the decision")
    decision_data = request.model_dump(exclude={"reviewer_message"})
    decision_data["reviewer_note"] = reviewer_message
    graph.invoke(Command(resume=decision_data), config)
    final_state = graph.get_state(config).values

    if final_state.get("error"):
        raise HTTPException(status_code=400, detail=final_state["error"])

    review = save_claim_review(
        db,
        {
            "claim_id": claim_id,
            "agent_recommendation": final_state["agent_recommendation"],
            "agent_reason": final_state["agent_reason"],
            "agent_confidence": final_state["agent_confidence"],
            "final_decision": final_state["final_decision"],
            "reviewer_id": final_state["reviewer_id"],
            "reviewer_note": final_state["reviewer_note"],
        },
    )

    return {
        "success": True,
        "status": "completed",
        "data": {
            "claim_id": review.claim_id,
            "final_decision": review.final_decision,
            "reviewer_id": review.reviewer_id,
            "reviewer_note": review.reviewer_note,
            "reviewed_at": review.reviewed_at,
        },
    }


