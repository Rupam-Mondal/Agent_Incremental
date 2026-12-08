# Motor Insurance RAG Project

This project answers motor insurance policy questions using RAG. The knowledge base is built from the policy PDFs available in the `data` folder.

## Day 1: Ingestion and retrieval

- Loaded both policy PDFs using `PyPDFLoader`.
- Added document metadata to separate claim-policy and policy-purchase content.
- Split the documents into overlapping chunks.
- Created Gemini embeddings and stored the chunks in ChromaDB.
- Implemented similarity retrieval to fetch relevant chunks for a question.

## Day 2: FastAPI, retrieval methods, and evaluation

- Wrapped the RAG flow in a FastAPI application with a `POST /chat` endpoint.
- Added Gemini-based question classification to select the correct document category.
- Added keyword retrieval using BM25.
- Added hybrid retrieval by combining similarity and keyword results.
- Used `GEMINI_MODEL` from the environment for the Gemini chat model.
- Added a standalone evaluation module in `src/eval`.
- Created a golden Q&A dataset with expected source documents and pages.
- Added Recall@5, MRR, and Context Precision@5 metrics.
- Stored the evaluation output in `src/eval/evaluation_results.md`.
