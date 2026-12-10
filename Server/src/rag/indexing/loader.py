from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader


DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def get_document_types():
    return sorted(path.name for path in DATA_DIR.iterdir() if path.is_dir())


def load_document():
    documents = []

    for pdf_path in sorted(DATA_DIR.rglob("*.pdf")):
        relative_path = pdf_path.relative_to(DATA_DIR)
        if len(relative_path.parts) < 2:
            continue

        document_type = relative_path.parts[0]
        pdf_documents = PyPDFLoader(str(pdf_path)).load()

        for document in pdf_documents:
            document.metadata["document_type"] = document_type
            document.metadata["document_id"] = pdf_path.stem.upper()
            document.metadata["source_pdf"] = pdf_path.name

        documents.extend(pdf_documents)

    return documents
