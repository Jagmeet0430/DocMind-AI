from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(documents, chunk_size=1000, chunk_overlap=200):
    if chunk_size < 1:
        raise ValueError("Chunk size must be greater than zero.")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Chunk overlap must be between zero and chunk size - 1.")

    non_empty_documents = [
        document for document in documents if document.page_content.strip()
    ]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )

    return [
        chunk
        for chunk in splitter.split_documents(non_empty_documents)
        if chunk.page_content.strip()
    ]