
import json
import logging
import math

from pathlib import Path

from app.config import RAW_DIR


EMBEDDINGS_FILE = (
    RAW_DIR / "embeddings" / "regulatory_embeddings.json"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


class RegulatoryVectorStore:
    """Lightweight semantic search using cosine similarity."""

    def __init__(self):

        self.chunks = []

        self.load_embeddings()

    def load_embeddings(self):
        """Load pre-generated regulatory embeddings."""

        if not EMBEDDINGS_FILE.exists():
            raise FileNotFoundError(
                f"Embeddings file not found: {EMBEDDINGS_FILE}"
            )

        with EMBEDDINGS_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.chunks = data["chunks"]

        if not self.chunks:
            raise ValueError("No embedded chunks available")

        logging.info(
            "Loaded %s regulatory vectors",
            len(self.chunks)
        )

    @staticmethod
    def cosine_similarity(vector_a, vector_b):
        """Calculate cosine similarity between two vectors."""

        if len(vector_a) != len(vector_b):
            raise ValueError("Vector dimensions do not match")

        dot_product = sum(
            a * b for a, b in zip(vector_a, vector_b)
        )

        magnitude_a = math.sqrt(
            sum(a * a for a in vector_a)
        )

        magnitude_b = math.sqrt(
            sum(b * b for b in vector_b)
        )

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (magnitude_a * magnitude_b)

    def search(self, query_embedding, top_k=5):
        """Return the most relevant regulatory document chunks."""

        if not query_embedding:
            raise ValueError("Query embedding cannot be empty")

        if len(query_embedding) != 768:
            raise ValueError(
                "Query embedding must contain 768 dimensions"
            )

        results = []

        for chunk in self.chunks:

            score = self.cosine_similarity(
                query_embedding,
                chunk["embedding"]
            )

            results.append({
                "chunk_id": chunk["chunk_id"],
                "document_name": chunk["document_name"],
                "source": chunk["source"],
                "page_number": chunk["page_number"],
                "text": chunk["text"],
                "similarity_score": score
            })

        results.sort(
            key=lambda item: item["similarity_score"],
            reverse=True
        )

        return results[:top_k]


if __name__ == "__main__":

    store = RegulatoryVectorStore()

    print("\nVector Store Verification")
    print("-" * 40)

    print("Total vectors:", len(store.chunks))

    first_vector = store.chunks[0]["embedding"]

    similarity = store.cosine_similarity(
        first_vector,
        first_vector
    )

    print("Vector dimensions:", len(first_vector))

    print(
        "Self-similarity:",
        round(similarity, 6)
    )

    print("\nVector store initialized successfully.")
