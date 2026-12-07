from langchain_community.document_loaders import PyPDFLoader
from pathlib import Path

def load_document():
    claim_purchase_path = "data/Claim_Purchase_policy.pdf"
    claim_path = "data/Claim_policy.pdf"

    if Path(claim_purchase_path).suffix.lower() != ".pdf" or Path(claim_path).suffix.lower() != ".pdf":
        print("Unsupported file format! Only PDF files are allowed.")
        return None, None

    claim_purchase_docs = PyPDFLoader(claim_purchase_path).load()
    claim_docs = PyPDFLoader(claim_path).load()

    for doc in claim_purchase_docs:
        doc.metadata["document_type"] = "claim_purchase_policy"
        doc.metadata["document_id"] = "CLAIM-PURCHASE-POLICY"

    for doc in claim_docs:
        doc.metadata["document_type"] = "claim_policy"
        doc.metadata["document_id"] = "CLAIM-POLICY"

    return claim_purchase_docs, claim_docs
