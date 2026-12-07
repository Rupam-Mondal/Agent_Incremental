from langchain_community.document_loaders import PyPDFLoader

def load_document():
    hr_loader = PyPDFLoader("data/hr_policy.pdf")
    it_loader = PyPDFLoader("data/it_sop.pdf")

    hr_docs = hr_loader.load()
    it_docs = it_loader.load()

    for doc in hr_docs:
        doc.metadata["document_type"] = "hr_policy"
        doc.metadata["document_id"] = "HR-POL-2026-01"

    for doc in it_docs:
        doc.metadata["document_type"] = "it_sop"
        doc.metadata["document_id"] = "IT-SOP-2026-03"

    return hr_docs , it_docs