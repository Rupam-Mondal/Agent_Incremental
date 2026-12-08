from rank_bm25 import BM25Okapi
from langchain_core.documents import Document

from src.config.vector_store import get_vector_store


def similarity_search(question, document_type):
    vector_store = get_vector_store()
    return vector_store.similarity_search(
        question, k=8, filter={"document_type": document_type}
    )


def keyword_search(question, document_type):
    vector_store = get_vector_store()
    results = vector_store.get(
        where={"document_type": document_type},
        include=["documents", "metadatas"],
    )
    documents = [
        Document(page_content=text, metadata=metadata or {})
        for text, metadata in zip(results["documents"], results["metadatas"])
    ]

    if not documents:
        return []

    bm25 = BM25Okapi([document.page_content.lower().split() for document in documents])
    scores = bm25.get_scores(question.lower().split())
    indexes = sorted(range(len(documents)), key=lambda index: scores[index], reverse=True)
    return [documents[index] for index in indexes[:8]]


def hybrid_search(question, document_type):
    documents = similarity_search(question, document_type) + keyword_search(question, document_type)
    unique_documents = []

    for document in documents:
        if document not in unique_documents:
            unique_documents.append(document)

    return unique_documents[:8]
