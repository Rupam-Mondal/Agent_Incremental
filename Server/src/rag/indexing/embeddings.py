from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

load_dotenv()

def store_embeddings(chunks):

    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    vector_store = Chroma(
        collection_name="knowledgehub",
        embedding_function=embeddings,
        persist_directory="./chroma_db"
    )

    vector_store.add_documents(chunks)

    return vector_store
