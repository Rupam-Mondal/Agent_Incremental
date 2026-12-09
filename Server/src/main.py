from fastapi import FastAPI , Depends
from pydantic import BaseModel
from typing import Literal

from src.rag.Retrieval.ask_llm import ask_llm
from src.config.db_config import Base, engine , get_db
from src.schemas.schema import User
from src.memory.memory import append_question, get_chat
from sqlalchemy.orm import Session
from src.auth.auth import create_user


Base.metadata.create_all(bind=engine)



app = FastAPI()


class ChatRequest(BaseModel):
    user_id: str
    question: str
    filter: Literal["similarity", "keyword", "hybrid"] = "similarity"

class UserRequest(BaseModel):
    user_id: str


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


