from hashlib import sha256
from pathlib import Path
import tempfile

from langchain_community.document_loaders import PyPDFLoader


def load_multiple_pdfs(uploaded_files):
    documents = []
    seen_hashes = set()

    for uploaded_file in uploaded_files:
        name = Path(uploaded_file.name).name
        if Path(name).suffix.lower() != ".pdf":
            raise ValueError(f"{name} is not a PDF file.")

        content = (
            uploaded_file.getvalue()
            if hasattr(uploaded_file, "getvalue")
            else uploaded_file.read()
        )
        if not content:
            raise ValueError(f"{name} is empty.")

        file_hash = sha256(content).hexdigest()
        if file_hash in seen_hashes:
            continue

        with tempfile.TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir) / name
            tmp_path.write_bytes(content)
            docs = PyPDFLoader(str(tmp_path)).load()

        docs = [doc for doc in docs if doc.page_content.strip()]
        if not docs:
            raise ValueError(f"{name} contains no extractable text.")

        for doc in docs:
            doc.metadata["source"] = name
            doc.metadata["file_hash"] = file_hash

        seen_hashes.add(file_hash)
        documents.extend(docs)

    return documents
