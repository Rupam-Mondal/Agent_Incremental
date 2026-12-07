from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()

embeddings = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")


def get_vector_store():
    return Chroma(
        collection_name="knowledgehub",
        embedding_function=embeddings,
        persist_directory="./chroma_db",
    )
