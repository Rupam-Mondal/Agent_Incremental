from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

from src.rag.Retrieval.ask_llm import ask_llm
from src.config.db_config import Base, engine

Base.metadata.create_all(bind=engine)



app = FastAPI()


class ChatRequest(BaseModel):
    question: str
    filter: Literal["similarity", "keyword", "hybrid"] = "similarity"


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        response = ask_llm(request.question, request.filter)
        return {"success": True, "data": response}
    except Exception as error:
        return {"success": False, "data": str(error)}
