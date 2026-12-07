from src.config.vector_store import get_vector_store

def store_embeddings(chunks):
    vector_store = get_vector_store()
    vector_store.add_documents(chunks)
    return vector_store
