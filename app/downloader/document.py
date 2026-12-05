
import logging

import certifi
import requests

from urllib.parse import urlsplit

from app.config import RAW_DIR, USER_AGENT
from app.ingestion.database import get_connection


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def get_file_extension(content, content_type, url):
    """Identify whether the downloaded document is PDF or HTML."""

    content_type = content_type.lower()

    if content.startswith(b"%PDF"):
        return ".pdf"

    if "text/html" in content_type:
        return ".html"

    if "application/pdf" in content_type:
        return ".pdf"

    path = urlsplit(url).path.lower()

    if path.endswith(".pdf"):
        return ".pdf"

    if path.endswith((".html", ".htm")):
        return ".html"

    beginning = content[:500].lower()

    if b"<html" in beginning or b"<!doctype html" in beginning:
        return ".html"

    raise ValueError("Unsupported document format")


def download_document(document):
    """Download one regulatory PDF or HTML document."""

    document_id = document["id"]
    source = document["source"]
    url = document["link"]

    if not url:
        raise ValueError("Document URL is empty")

    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=45,
        verify=certifi.where()
    )

    response.raise_for_status()

    extension = get_file_extension(
        response.content,
        response.headers.get("Content-Type", ""),
        url
    )

    filename = f"{source.lower()}_{document_id}{extension}"
    file_path = RAW_DIR / filename

    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(response.content)

    return file_path


def run_downloader():
    """Download landing pages for newly discovered documents."""

    logging.info("Starting regulatory document downloader")

    conn = get_connection()

    try:
        documents = conn.execute("""
            SELECT id, source, title, link
            FROM regulatory_documents
            WHERE processing_status = 'discovered'
            ORDER BY id
        """).fetchall()

        logging.info(
            "New documents waiting for page download: %s",
            len(documents)
        )

        downloaded_count = 0
        failed_count = 0

        for document in documents:

            try:
                file_path = download_document(document)

                conn.execute("""
                    UPDATE regulatory_documents
                    SET processing_status = 'page_downloaded'
                    WHERE id = ?
                      AND processing_status = 'discovered'
                """, (document["id"],))

                conn.commit()
                downloaded_count += 1

                logging.info(
                    "Page downloaded [%s]: %s -> %s",
                    document["source"],
                    document["title"],
                    file_path.name
                )

            except Exception:
                failed_count += 1

                logging.exception(
                    "Page download failed for document ID %s: %s",
                    document["id"],
                    document["title"]
                )

        logging.info(
            "Page downloader completed: %s downloaded, %s failed",
            downloaded_count,
            failed_count
        )

    finally:
        conn.close()


if __name__ == "__main__":
    run_downloader()
