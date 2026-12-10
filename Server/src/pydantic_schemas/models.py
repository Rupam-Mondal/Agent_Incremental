from datetime import date

from fastapi import FastAPI , Depends, HTTPException
from pydantic import BaseModel
from typing import Literal

class ChatRequest(BaseModel):
    user_id: str
    question: str
    filter: Literal["similarity", "keyword", "hybrid"] = "similarity"

class UserRequest(BaseModel):
    user_id: str


class ClaimRequest(BaseModel):
    user_id: str
    claim_id: str
    policy_number: str
    incident_date: date
    claim_status: str
    vehicle_type: str
    damage_type: str
    severity: str
    reported_description: str
    estimated_damage_amount: float
    assigned_team: str


class AdminDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer_id: str = "admin"
    reviewer_note: str = ""
