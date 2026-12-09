from src.rag.indexing.loader import load_document
from src.rag.indexing.splitter import split_documents
from src.rag.indexing.embeddings import store_embeddings

def rag_pipeline():
    documents = load_document()
    all_chunks = split_documents(documents)

    vector_store = store_embeddings(all_chunks)
    print("Stored in database successfully")

    return vector_store



rag_pipeline()
