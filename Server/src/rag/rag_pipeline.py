from src.rag.indexing.loader import load_document
from src.rag.indexing.splitter import split_documents
from src.rag.indexing.embeddings import store_embeddings
from src.config.vector_store import get_vector_store

def rag_pipeline():
    documents = load_document()
    all_chunks = split_documents(documents)

    # Rebuild the collection so restarting the service does not duplicate chunks.
    get_vector_store().delete_collection()
    vector_store = store_embeddings(all_chunks)
    print("Stored in database successfully")

    return vector_store



if __name__ == "__main__":
    rag_pipeline()
