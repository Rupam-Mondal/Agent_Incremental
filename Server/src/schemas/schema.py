from datetime import date, datetime

from sqlalchemy import Date, Float, String, JSON
from sqlalchemy.ext.mutable import MutableList
from sqlalchemy.orm import Mapped, mapped_column

from src.config.db_config import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    chat: Mapped[list[dict[str, str] | str]] = mapped_column(MutableList.as_mutable(JSON), default=list)


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), nullable=False)
    policy_number: Mapped[str] = mapped_column(String(100))
    incident_date: Mapped[date] = mapped_column(Date)
    claim_status: Mapped[str] = mapped_column(String(100))
    vehicle_type: Mapped[str] = mapped_column(String(100))
    damage_type: Mapped[str] = mapped_column(String(100))
    severity: Mapped[str] = mapped_column(String(100))
    reported_description: Mapped[str] = mapped_column(String)
    estimated_damage_amount: Mapped[float] = mapped_column(Float)
    assigned_team: Mapped[str] = mapped_column(String(100))
    officer_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reviewer_message: Mapped[str | None] = mapped_column(String(500), nullable=True)


class ClaimReview(Base):
    __tablename__ = "claim_reviews"

    claim_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    agent_recommendation: Mapped[str] = mapped_column(String(50))
    agent_reason: Mapped[str] = mapped_column(String)
    agent_confidence: Mapped[float] = mapped_column(Float)
    final_decision: Mapped[str] = mapped_column(String(50))
    reviewer_id: Mapped[str] = mapped_column(String(100))
    reviewer_note: Mapped[str] = mapped_column(String, default="")
    reviewed_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
