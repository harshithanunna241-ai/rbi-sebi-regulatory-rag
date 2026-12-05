
import json
import logging
import requests

from datetime import datetime, timezone

from app.config import RAW_DIR


INPUT_FILE = RAW_DIR / "chunks" / "regulatory_chunks.json"

OUTPUT_DIR = RAW_DIR / "embeddings"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "regulatory_embeddings.json"

OLLAMA_URL = "http://localhost:11434/api/embeddings"

EMBEDDING_MODEL = "nomic-embed-text"

EXPECTED_DIMENSIONS = 768

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def generate_embedding(text):
    """Generate a numerical vector using Ollama."""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": EMBEDDING_MODEL,
            "prompt": f"search_document: {text}"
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


def run_embedding():
    """Generate embeddings for all regulatory document chunks."""

    logging.info("Starting regulatory embedding generation")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Chunk file not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        chunks = json.load(file)

    logging.info(
        "Chunks available for embedding: %s",
        len(chunks)
    )

    embedded_chunks = []

    for index, chunk in enumerate(chunks, start=1):

        logging.info(
            "Generating embedding %s/%s: %s",
            index,
            len(chunks),
            chunk["chunk_id"]
        )

        embedding = generate_embedding(chunk["text"])

        embedded_chunks.append({
            **chunk,
            "embedding": embedding,
            "embedding_model": EMBEDDING_MODEL
        })

    output_data = {
        "metadata": {
            "model": EMBEDDING_MODEL,
            "dimensions": EXPECTED_DIMENSIONS,
            "total_chunks": len(embedded_chunks),
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat()
        },
        "chunks": embedded_chunks
    }

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output_data,
            file,
            ensure_ascii=False
        )

    logging.info(
        "Embedding generation completed successfully"
    )

    logging.info(
        "Total embeddings generated: %s",
        len(embedded_chunks)
    )

    logging.info(
        "Saved embeddings to: %s",
        OUTPUT_FILE
    )


if __name__ == "__main__":
    run_embedding()
