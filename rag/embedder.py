from langchain_community.vectorstores import FAISS
from rag.config import EMBEDDING_MODEL, VECTOR_STORE_DIR, get_api_key

_embedding_model = None


def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        api_key = get_api_key()
        try:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
        except ImportError as exc:
            raise RuntimeError(
                "Gemini integration is missing. Install dependencies with "
                "python -m pip install -r requirements.txt."
            ) from exc

        _embedding_model = GoogleGenerativeAIEmbeddings(
            model=EMBEDDING_MODEL,
            api_key=api_key,
        )
    return _embedding_model


def load_vector_store():
    index_path = VECTOR_STORE_DIR / "index.faiss"
    documents_path = VECTOR_STORE_DIR / "index.pkl"
    if not index_path.exists() and not documents_path.exists():
        return None
    if not index_path.exists() or not documents_path.exists():
        raise RuntimeError(
            f"The persisted FAISS index in {VECTOR_STORE_DIR} is incomplete. "
            "The existing files were left untouched."
        )

    return FAISS.load_local(
        str(VECTOR_STORE_DIR),
        get_embedding_model(),
        allow_dangerous_deserialization=True,
        normalize_L2=True,
    )


def build_vector_store(chunks):
    if not chunks:
        raise ValueError("No non-empty document chunks were provided.")

    vector_store = load_vector_store()
    if vector_store is None:
        vector_store = FAISS.from_documents(
            documents=chunks,
            embedding=get_embedding_model(),
            normalize_L2=True,
        )
    else:
        indexed_file_hashes = {
            document.metadata.get("file_hash")
            for document_id in vector_store.index_to_docstore_id.values()
            if (document := vector_store.docstore.search(document_id))
            and hasattr(document, "metadata")
        }
        new_chunks = [
            chunk
            for chunk in chunks
            if not chunk.metadata.get("file_hash")
            or chunk.metadata.get("file_hash") not in indexed_file_hashes
        ]
        if not new_chunks:
            return vector_store
        vector_store.add_documents(new_chunks)

    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(VECTOR_STORE_DIR))
    return vector_store
