from src.config.vector_store import get_vector_store



def retrieve(question, document_type):
    vector_store = get_vector_store()
    return vector_store.as_retriever(
        search_kwargs={"k": 8, "filter": {"document_type": document_type}}
    ).invoke(question)
