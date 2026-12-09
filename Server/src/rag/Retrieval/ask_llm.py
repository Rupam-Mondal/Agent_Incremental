import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from src.rag.Retrieval.retrieve import hybrid_search, keyword_search, similarity_search
from src.rag.indexing.loader import get_document_types
from src.tools.tools import calculate_repair_price

load_dotenv()

def ask_llm(question, filter="similarity", chat_history=None):
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    llm_with_tools = llm.bind_tools([calculate_repair_price])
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

    documents = []
    if category in document_types:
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
        """Answer using the context and any available tools. Use the chat history to understand the conversation.

If the user asks for a repair price, repair cost, estimate, or expected repair amount, you must call the calculate_repair_price tool before answering. Do this even when the context is empty. Do not say the context is insufficient for a repair-cost question when that tool can calculate the amount.

For questions that do not need a tool, say the context is insufficient only if none of the context answers the question.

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
    response = llm_with_tools.invoke(message)

    if not response.tool_calls:
        return response.text

    tool_map = {calculate_repair_price.name: calculate_repair_price}
    tool_messages = []
    for tool_call in response.tool_calls:
        selected_tool = tool_map.get(tool_call["name"])
        if selected_tool is None:
            continue
        tool_result = selected_tool.invoke(tool_call["args"])
        tool_messages.append(
            ToolMessage(content=tool_result, tool_call_id=tool_call["id"])
        )

    if not tool_messages:
        return "I could not run the requested tool."

    final_response = llm.invoke([HumanMessage(content=message[0].content), response, *tool_messages])
    answer = final_response.text

    return answer


