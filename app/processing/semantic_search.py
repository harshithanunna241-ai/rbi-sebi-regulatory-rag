
import logging

from app.processing.query_embedder import generate_query_embedding
from app.processing.vector_store import RegulatoryVectorStore


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def semantic_search(
    query,
    top_k=5,
    source_filter=None,
    document_filter=None
):
    """Search regulatory documents with optional metadata filters."""

    logging.info("Starting semantic search")

    query_embedding = generate_query_embedding(query)

    vector_store = RegulatoryVectorStore()

    results = vector_store.search(
        query_embedding,
        top_k=len(vector_store.chunks)
    )

    if source_filter:
        results = [
            item for item in results
            if item["source"].upper() == source_filter.upper()
        ]

    if document_filter:
        results = [
            item for item in results
            if item["document_name"].lower()
            == document_filter.lower()
        ]

    return results[:top_k]


if __name__ == "__main__":

    question = "What is the latest RBI repo rate?"

    results = semantic_search(
        question,
        top_k=5,
        source_filter="RBI",
        document_filter="rbi_1"
    )

    print("\nRBI FILTERED SEMANTIC SEARCH")
    print("=" * 60)

    for index, result in enumerate(results, start=1):

        print(f"\nRank: {index}")
        print("Document:", result["document_name"])
        print("Chunk:", result["chunk_id"])
        print("Page:", result["page_number"])
        print(
            "Similarity:",
            round(result["similarity_score"], 4)
        )
        print("Text:", result["text"][:600])

    print("\nRBI semantic search completed.")
