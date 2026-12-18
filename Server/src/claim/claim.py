from sqlalchemy.orm import Session

from datetime import datetime

from src.schemas.schema import Claim, ClaimReview


def create_claim(db: Session, claim_data: dict):
    claim = Claim(**claim_data)
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return claim


def get_claim_details(db: Session, claim_id: str):
    return db.get(Claim, claim_id)

def get_all_claims(db: Session):
    claims = db.query(Claim).all()
    return claims


def get_claims_by_status(db: Session, status: str):
    return db.query(Claim).filter(Claim.claim_status == status).all()


def update_claim_status(db: Session, claim_id: str, status: str):
    claim = db.get(Claim, claim_id)
    if not claim:
        return None
    claim.claim_status = status
    db.commit()
    db.refresh(claim)
    return claim


def update_officer_message(db: Session, claim_id: str, message: str):
    claim = db.get(Claim, claim_id)
    if not claim:
        return None
    claim.officer_message = message
    db.commit()
    db.refresh(claim)
    return claim


def get_claim_review(db: Session, claim_id: str):
    return db.get(ClaimReview, claim_id)


def save_claim_review(db: Session, review_data: dict):
    review = db.get(ClaimReview, review_data["claim_id"])

    if not review:
        review = ClaimReview(**review_data)
        db.add(review)
    else:
        for key, value in review_data.items():
            setattr(review, key, value)
        review.reviewed_at = datetime.utcnow()

    claim = db.get(Claim, review_data["claim_id"])
    if claim:
        claim.claim_status = review_data["final_decision"]
        claim.reviewer_message = review_data.get("reviewer_note", "")

    db.commit()
    db.refresh(review)
    return review
