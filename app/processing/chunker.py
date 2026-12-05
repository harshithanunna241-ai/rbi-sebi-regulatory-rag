
import json
import logging
import re

from datetime import datetime, timezone

from app.config import RAW_DIR


INPUT_DIR = RAW_DIR / "cleaned_text"
OUTPUT_DIR = RAW_DIR / "chunks"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def split_into_chunks(text):
    """Split document text into overlapping chunks."""

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + CHUNK_SIZE

        chunk_words = words[start:end]

        chunk_text = " ".join(chunk_words)

        if chunk_text.strip():

            chunks.append(chunk_text)

        if end >= len(words):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def extract_page_number(chunk_text):
    """Find the page number associated with a chunk."""

    match = re.search(
        r"Page\s+(\d+)",
        chunk_text,
        re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    return None


def run_chunking():
    """Create searchable chunks from cleaned documents."""

    logging.info("Starting regulatory document chunking")

    files = sorted(INPUT_DIR.glob("*.txt"))

    all_chunks = []

    for file_path in files:

        try:

            text = file_path.read_text(
                encoding="utf-8"
            )

            document_chunks = split_into_chunks(text)

            for index, chunk_text in enumerate(
                document_chunks,
                start=1
            ):

                all_chunks.append({
                    "chunk_id": (
                        f"{file_path.stem}_chunk_{index}"
                    ),
                    "document_name": file_path.stem,
                    "source": file_path.stem.split("_")[0].upper(),
                    "page_number": extract_page_number(
                        chunk_text
                    ),
                    "chunk_index": index,
                    "text": chunk_text,
                    "created_at": datetime.now(
                        timezone.utc
                    ).isoformat()
                })

            logging.info(
                "%s: %s chunks created",
                file_path.name,
                len(document_chunks)
            )

        except Exception:

            logging.exception(
                "Chunking failed for %s",
                file_path.name
            )

    output_path = OUTPUT_DIR / "regulatory_chunks.json"

    with output_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_chunks,
            file,
            ensure_ascii=False,
            indent=4
        )

    logging.info(
        "Chunking completed: %s total chunks",
        len(all_chunks)
    )

    logging.info(
        "Saved chunks to %s",
        output_path
    )


if __name__ == "__main__":
    run_chunking()
