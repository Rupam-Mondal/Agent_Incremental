from langchain_community.document_loaders import PyPDFLoader
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader

def load_document():

    hr_path = "data/hr_policy.pdf"
    it_path = "data/it_sop.pdf"

    if Path(hr_path).suffix.lower() != ".pdf" or Path(it_path).suffix.lower() != ".pdf":
        print("Unsupported file format! Only PDF files are allowed.")
        return None, None

    hr_loader = PyPDFLoader(hr_path)
    it_loader = PyPDFLoader(it_path)

    hr_docs = hr_loader.load()
    it_docs = it_loader.load()

    for doc in hr_docs:
        doc.metadata["document_type"] = "hr_policy"
        doc.metadata["document_id"] = "HR-POL-2026-01"

    for doc in it_docs:
        doc.metadata["document_type"] = "it_sop"
        doc.metadata["document_id"] = "IT-SOP-2026-03"

    return hr_docs, it_docs