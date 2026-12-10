from datetime import date

from fastapi import FastAPI , Depends, HTTPException
from pydantic import BaseModel
from typing import Literal

from src.rag.Retrieval.ask_llm import ask_llm
from src.config.db_config import Base, engine , get_db
from src.schemas.schema import User
from src.memory.memory import append_question, get_chat
from sqlalchemy.orm import Session
from src.auth.auth import create_user
from src.claim.claim import create_claim, get_claim_details , get_all_claims
from src.pydantic_schemas.models import ChatRequest , ClaimRequest , UserRequest


Base.metadata.create_all(bind=engine)



app = FastAPI()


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


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        chat_history = get_chat(request.user_id)
        if chat_history is None:
            return {"success": False, "data": "User not found"}

        response = ask_llm(request.question, request.filter, chat_history)
        append_question(request.user_id, request.question)
        return {"success": True, "data": response}
    except Exception as error:
        return {"success": False, "data": str(error)}
    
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


@app.post("/register")
def register_claim(request: ClaimRequest, db: Session = Depends(get_db)):
    if get_claim_details(db, request.claim_id):
        raise HTTPException(status_code=409, detail="Claim already exists")

    claim = create_claim(db, request.model_dump())
    return {
        "success": True,
        "data": {
            "claim_id": claim.claim_id,
            "policy_number": claim.policy_number,
            "incident_date": claim.incident_date,
            "claim_status": claim.claim_status,
            "vehicle_type": claim.vehicle_type,
            "damage_type": claim.damage_type,
            "severity": claim.severity,
            "reported_description": claim.reported_description,
            "estimated_damage_amount": claim.estimated_damage_amount,
            "assigned_team": claim.assigned_team
        }
    }


@app.get("/get/{claim_id}")
def get_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = get_claim_details(db, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    return {
        "success": True,
        "data": {
            "claim_id": claim.claim_id,
            "policy_number": claim.policy_number,
            "incident_date": claim.incident_date,
            "claim_status": claim.claim_status,
            "vehicle_type": claim.vehicle_type,
            "damage_type": claim.damage_type,
            "severity": claim.severity,
            "reported_description": claim.reported_description,
            "estimated_damage_amount": claim.estimated_damage_amount,
            "assigned_team": claim.assigned_team
        }
    }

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

@app.post("/process/claim/{claim_id}")
def process_claim(claim_id):
    pass


