import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from src.rag.Retrieval.retrieve import hybrid_search, keyword_search, similarity_search

load_dotenv()

DOC_TYPE = [
    "claim_purchase_policy",
    "claim_policy"
]


def ask_llm(question, filter="similarity", chat_history=None):
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    category_prompt = ChatPromptTemplate.from_template(
        """Classify the question into one category only: claim_purchase_policy or claim_policy.

Question:
{question}
"""
    )
    category_message = category_prompt.format_messages(question=question)
    category = llm.invoke(category_message).text.strip().lower()

    if category not in DOC_TYPE:
        return "I could not identify which car policy applies to this question."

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
Rules:-
Answer should be formal, do not start with:- based on provided context , from database what i have found.
directly start with information.
if someone ask normal greetings question answer that but if it is apart from greeting just reply:- I will not be able to answer this question <-- like this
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


