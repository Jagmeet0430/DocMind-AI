
import math


def retrieve_relevant_chunks(query, vector_store, k=4):
    if not query or not str(query).strip():
        raise ValueError("Search query cannot be empty.")
    if vector_store is None:
        raise ValueError("Vector store is not initialized.")
    if k < 1:
        raise ValueError("Top K must be greater than zero.")

    results = vector_store.similarity_search_with_score(query, k=k)
    return [
        document
        for document, distance in results
        if 1 - math.sqrt(max(float(distance), 0.0) / 2) >= 0.2
    ]
