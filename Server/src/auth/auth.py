from sqlalchemy.orm import Session

from src.schemas.schema import User


def create_user(db: Session, user_id: str):
    user = db.get(User, user_id)

    if user:
        return user

    user = User(user_id=user_id, chat=[])
    db.add(user)
    db.commit()
    db.refresh(user)
    return {
        "user":user
    }