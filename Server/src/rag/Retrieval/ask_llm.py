from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.rag.Retrieval.retrieve import retrieve

load_dotenv()

DOC_TYPE = [
    "claim_purchase_policy",
    "claim_policy"
]


def ask_llm(question):
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")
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

    documents = retrieve(question, category)
    context = ""
    for doc in documents:
        context += f"{doc.page_content}\n\n"

    print("\nRetrieved chunks:\n", context)

    prompt = ChatPromptTemplate.from_template(
        """Answer only from the context. Say the context is insufficient only if none of the context answers the question.

Context:
{context}

Original question:
{question}
"""
    )
    message = prompt.format_messages(context=context, question=question)
    response = llm.invoke(message)
    answer = response.text

    return answer


if __name__ == "__main__":
    question = input("Ask a question: ")
    answer = ask_llm(question)
    print("\nAnswer:\n", answer)
