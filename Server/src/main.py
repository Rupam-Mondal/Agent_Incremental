from fastapi import FastAPI
from pydantic import BaseModel

from src.rag.Retrieval.ask_llm import ask_llm


app = FastAPI()


class ChatRequest(BaseModel):
    question: str


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        response = ask_llm(request.question)
        return {"success": True, "data": response}
    except Exception as error:
        return {"success": False, "data": str(error)}
