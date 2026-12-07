from src.rag.indexing.loader import load_document
from src.rag.indexing.splitter import split_documents
from src.rag.indexing.embeddings import store_embeddings

def rag_pipeline():
    hr_docs, it_docs = load_document()
    hr_chunks = split_documents(hr_docs)
    it_chunks = split_documents(it_docs)

    all_chunks = hr_chunks + it_chunks

    vector_store = store_embeddings(all_chunks)
    print("Stored in database successfully")

    return vector_store



rag_pipeline()