from sqlalchemy.orm import Session

from src.schemas.schema import Claim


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
