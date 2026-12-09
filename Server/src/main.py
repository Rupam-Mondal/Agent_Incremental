from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

from src.rag.Retrieval.ask_llm import ask_llm
from src.config.db_config import Base, engine
from src.schemas.schema import User
from src.memory.memory import append_question, get_chat

Base.metadata.create_all(bind=engine)



app = FastAPI()


class ChatRequest(BaseModel):
    user_id: str
    question: str
    filter: Literal["similarity", "keyword", "hybrid"] = "similarity"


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
