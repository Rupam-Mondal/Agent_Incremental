import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from src.rag.Retrieval.retrieve import hybrid_search, keyword_search, similarity_search
from src.rag.indexing.loader import get_document_types
from src.tools.tools import calculate_repair_price, guide_motor_claim_process

load_dotenv()

def ask_llm(question, filter="similarity", chat_history=None):
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    llm_with_tools = llm.bind_tools([calculate_repair_price, guide_motor_claim_process])
    document_types = get_document_types()
    category_prompt = ChatPromptTemplate.from_template(
        """First decide whether the current message is about motor/vehicle insurance, policies,
coverage, claims, claim status or processing, required documents, or vehicle repair estimates.
Use earlier conversation to recognize relevant follow-up questions. Greetings and brief small
talk are in scope. For unrelated general knowledge questions (for example, asking for a city
or country's capital), return out_of_scope.

If in scope, choose the document category most likely to answer the current message: {document_types}.
For a greeting or a relevant message that needs no documents, return none.
Return only a category name, none, or out_of_scope.

Earlier conversation:
{chat_history}

Question:
{question}
"""
    )
    category_message = category_prompt.format_messages(
        question=question,
        document_types=", ".join(document_types),
        chat_history="\n".join(chat_history or []),
    )
    category = llm.invoke(category_message).text.strip().lower()
    if category == "out_of_scope":
        return "Hey, I’m an insurance agent, so I can help with vehicle insurance, policies, claims, and repair estimates."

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
        source_pdf = doc.metadata.get("source_pdf") or doc.metadata.get("document_id", "Unknown")
        page = doc.metadata.get("page")
        page_label = f", page {page + 1}" if isinstance(page, int) else ""
        context += f"Source PDF: {source_pdf}{page_label}\n{doc.page_content}\n\n"

    print("\nRetrieved chunks:\n", context)

    prompt = ChatPromptTemplate.from_template(
        """Answer the current message first. A greeting needs only a brief greeting in return.
If the user refers back to something, use the closest relevant earlier message to identify the subject.
Carry forward details the user supplied, such as their vehicle type. Treat earlier questions as conversation history, never as evidence of policy terms.

Read the retrieved passages for the specific issue the user is asking about. Combine details that apply to the same situation.
Each passage includes its source PDF. Use that source when the user asks which policy or document applies. Mention the PDF filename exactly when it is relevant, and do not invent a policy name that is absent from the source metadata.
Keep each limit, exception, or condition attached to the rule it qualifies. Leave out passages about other situations.
Lead with the answer in plain language, then explain what it means for the user. Add a short example or steps when they make a difficult point clearer.
Use your own wording and reasoning. Any example you introduce should be clearly hypothetical. Ground claims about coverage, prices, percentages, and procedures in the passages or an applicable tool result.

Use a tool when its description fits the request. If a missing user detail would change the answer, ask one focused question.
If the evidence answers only part of the question, explain that part and identify the gap. A repair estimate, for example, cannot establish a policy premium.

Retrieved passages:
{context}

Earlier conversation:
{chat_history}

Current user message:
{question}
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

    tool_map = {
        calculate_repair_price.name: calculate_repair_price,
        guide_motor_claim_process.name: guide_motor_claim_process,
    }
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


