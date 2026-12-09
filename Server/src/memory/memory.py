from src.config.db_config import SessionLocal
from src.schemas.schema import User


def get_chat(user_id):
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if not user:
            return None
        return user.chat
    finally:
        db.close()


def append_question(user_id, question):
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if not user:
            return False
        user.chat.append(question)
        db.commit()
        return True
    finally:
        db.close()
