from sqlalchemy import func, update

from src.config.db_config import SessionLocal
from src.schemas.schema import User


def get_chat(user_id):
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if not user:
            return None
        return [
            f"user: {message}" if isinstance(message, str)
            else f"{message['role']}: {message['content']}"
            for message in user.chat
        ]
    finally:
        db.close()


def append_exchange(user_id, question, answer):
    statement = update(User).where(User.user_id == user_id).values(
        chat=func.json_insert(
            User.chat,
            "$[#]", func.json_object("role", "user", "content", question),
            "$[#]", func.json_object("role", "assistant", "content", answer),
        )
    )
    with SessionLocal.begin() as db:
        return db.execute(statement).rowcount == 1
