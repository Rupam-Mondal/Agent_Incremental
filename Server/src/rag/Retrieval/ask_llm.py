import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from src.rag.Retrieval.retrieve import hybrid_search, keyword_search, similarity_search
from src.rag.indexing.loader import get_document_types

load_dotenv()

def ask_llm(question, filter="similarity", chat_history=None):
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    document_types = get_document_types()
    category_prompt = ChatPromptTemplate.from_template(
        """Classify the question into one category only from this list: {document_types}.
Return only the category name, with no explanation.

Question:
{question}
"""
    )
    category_message = category_prompt.format_messages(
        question=question,
        document_types=", ".join(document_types),
    )
    category = llm.invoke(category_message).text.strip().lower()

    if category not in document_types:
        return "I could not identify the document category for this question."

    if filter == "keyword":
        documents = keyword_search(question, category)
    elif filter == "hybrid":
        documents = hybrid_search(question, category)
    else:
        documents = similarity_search(question, category)
    context = ""
    for doc in documents:
        context += f"{doc.page_content}\n\n"

    print("\nRetrieved chunks:\n", context)

    prompt = ChatPromptTemplate.from_template(
        """Answer only from the context. Use the chat history to understand the conversation. Say the context is insufficient only if none of the context answers the question.

Context:
{context}

Chat history:
{chat_history}

Original question:
{question}
in response do not start like this:- Based on given context , start directly by giving info about the question
"""
    )
    message = prompt.format_messages(
        context=context,
        chat_history="\n".join(chat_history or []),
        question=question
    )
    response = llm.invoke(message)
    answer = response.text

    return answer


