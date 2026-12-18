from datetime import date

from fastapi import FastAPI , Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

class ChatRequest(BaseModel):
    user_id: str
    question: str
    filter: Literal["similarity", "keyword", "hybrid"] = "similarity"

class UserRequest(BaseModel):
    user_id: str


class ClaimRequest(BaseModel):
    user_id: str
    policy_number: str
    incident_date: date
    vehicle_type: str
    damage_type: str
    severity: str
    reported_description: str
    assigned_team: str


class AdminDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer_id: str = "admin"
    reviewer_message: str = Field(min_length=1, max_length=500)


class OfficerMessageRequest(BaseModel):
    officer_message: str = Field(default="", max_length=500)
