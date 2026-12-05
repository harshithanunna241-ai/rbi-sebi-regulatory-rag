
import logging
import requests


OLLAMA_URL = "http://localhost:11434/api/embeddings"

EMBEDDING_MODEL = "nomic-embed-text"

EXPECTED_DIMENSIONS = 768


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def generate_query_embedding(query):
    """Generate an embedding for a user's search query."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty")

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": EMBEDDING_MODEL,
            "prompt": f"search_query: {query.strip()}"
        },
        timeout=120
    )

    response.raise_for_status()

    embedding = response.json().get("embedding")

    if not embedding:
        raise ValueError("Ollama returned an empty embedding")

    if len(embedding) != EXPECTED_DIMENSIONS:
        raise ValueError(
            f"Expected {EXPECTED_DIMENSIONS} dimensions, "
            f"received {len(embedding)}"
        )

    return embedding


if __name__ == "__main__":

    test_query = "What is the RBI standing liquidity facility?"

    print("Testing query embedding...")

    vector = generate_query_embedding(test_query)

    print("Query:", test_query)
    print("Embedding dimensions:", len(vector))
    print("Query embedding generated successfully.")
