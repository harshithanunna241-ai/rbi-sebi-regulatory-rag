
import logging

from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit, parse_qs, unquote

import certifi
import requests

from bs4 import BeautifulSoup

from app.config import RAW_DIR, USER_AGENT
from app.ingestion.database import get_connection


PDF_DIR = RAW_DIR / "pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/pdf,*/*"
})


def get_html_path(document):
    return RAW_DIR / (
        f"{document['source'].lower()}_{document['id']}.html"
    )


def get_pdf_path(document):
    return PDF_DIR / (
        f"{document['source'].lower()}_{document['id']}.pdf"
    )


def is_valid_pdf(file_path):
    """Check that a local file has a PDF signature."""

    return (
        file_path.exists()
        and file_path.is_file()
        and file_path.stat().st_size > 5
        and file_path.open("rb").read(5) == b"%PDF-"
    )


def find_pdf_url(document):
    """Find the primary regulatory PDF URL."""

    html_path = get_html_path(document)

    if not html_path.exists():
        raise FileNotFoundError(
            f"HTML page not found: {html_path}"
        )

    html = html_path.read_text(
        encoding="utf-8",
        errors="ignore"
    )

    soup = BeautifulSoup(html, "html.parser")
    source = document["source"].upper()

    if source == "RBI":

        candidates = []

        for anchor in soup.find_all("a", href=True):

            href = anchor.get("href", "").strip()

            if ".pdf" not in href.lower():
                continue

            absolute_url = urljoin(document["link"], href)

            candidates.append(absolute_url)

        if not candidates:
            raise ValueError(
                "No PDF links found on RBI notification page"
            )

        relevant = [
            url for url in candidates
            if "/notification/pdfs/" in url.lower()
        ]

        if len(relevant) == 1:
            return relevant[0]

        if len(relevant) > 1:
            raise ValueError(
                "Multiple RBI notification PDFs found; "
                "manual verification required"
            )

        if len(candidates) == 1:
            return candidates[0]

        raise ValueError(
            "Could not safely identify the primary RBI PDF"
        )

    if source == "SEBI":

        for iframe in soup.find_all("iframe", src=True):

            iframe_url = urljoin(
                document["link"],
                iframe.get("src", "")
            )

            query = parse_qs(
                urlsplit(iframe_url).query
            )

            file_urls = query.get("file", [])

            if file_urls:

                candidate = unquote(file_urls[0])

                if ".pdf" in candidate.lower():
                    return candidate

        for anchor in soup.find_all("a", href=True):

            href = anchor.get("href", "")

            if ".pdf" in href.lower():
                return urljoin(document["link"], href)

    raise ValueError(
        f"No primary PDF attachment found for "
        f"{source} document {document['id']}"
    )


def download_pdf(document, pdf_url):
    """Download a PDF and reject HTML or challenge responses."""

    response = SESSION.get(
        pdf_url,
        timeout=60,
        verify=certifi.where()
    )

    response.raise_for_status()

    content = response.content
    content_type = response.headers.get(
        "Content-Type", ""
    ).lower()

    if not content.startswith(b"%PDF-"):

        preview = content[:10000].decode(
            "utf-8",
            errors="ignore"
        ).lower()

        if (
            "support id" in preview
            or "testing whether you are a human" in preview
            or "captcha" in preview
            or "enable javascript" in preview
        ):
            raise RuntimeError(
                "blocked_or_challenged: source returned "
                "an automated-access challenge"
            )

        if (
            "text/html" in content_type
            or b"<html" in content[:1000].lower()
        ):
            raise RuntimeError(
                "HTML response received instead of a PDF"
            )

        raise ValueError(
            "Response does not contain a valid PDF signature"
        )

    file_path = get_pdf_path(document)

    # Never overwrite a previously verified local PDF.
    if is_valid_pdf(file_path):
        logging.info(
            "Preserving existing PDF: %s",
            file_path.name
        )
        return file_path

    file_path.write_bytes(content)

    return file_path


def initialize_attachment_table(conn):
    """Create attachment tracking table if necessary."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS regulatory_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL UNIQUE,
            attachment_url TEXT NOT NULL,
            file_path TEXT,
            status TEXT NOT NULL,
            downloaded_at TEXT,
            error_message TEXT,
            FOREIGN KEY(document_id)
                REFERENCES regulatory_documents(id)
        )
    """)

    conn.commit()


def save_attachment_status(
    conn,
    document_id,
    attachment_url,
    status,
    file_path=None,
    error_message=None
):
    """Save attachment status and corresponding document status."""

    downloaded_at = (
        datetime.now(timezone.utc).isoformat()
        if status == "downloaded"
        else None
    )

    conn.execute("""
        INSERT INTO regulatory_attachments (
            document_id,
            attachment_url,
            file_path,
            status,
            downloaded_at,
            error_message
        )
        VALUES (?, ?, ?, ?, ?, ?)

        ON CONFLICT(document_id) DO UPDATE SET
            attachment_url = excluded.attachment_url,
            file_path = excluded.file_path,
            status = excluded.status,
            downloaded_at = excluded.downloaded_at,
            error_message = excluded.error_message
    """, (
        document_id,
        attachment_url,
        str(file_path) if file_path else None,
        status,
        downloaded_at,
        error_message
    ))

    document_status = {
        "downloaded": "attachment_downloaded",
        "blocked_or_challenged": "attachment_blocked",
        "failed": "attachment_failed"
    }[status]

    conn.execute("""
        UPDATE regulatory_documents
        SET processing_status = ?
        WHERE id = ?
    """, (document_status, document_id))

    conn.commit()


def run_attachment_downloader():
    """Download attachments without overwriting valid local PDFs."""

    logging.info("Starting PDF attachment downloader")

    conn = get_connection()

    try:

        initialize_attachment_table(conn)

        documents = conn.execute("""
            SELECT
                d.id,
                d.source,
                d.title,
                d.link,
                a.attachment_url,
                a.file_path,
                a.status AS attachment_status
            FROM regulatory_documents d
            LEFT JOIN regulatory_attachments a
                ON d.id = a.document_id
            WHERE d.processing_status IN (
                'page_downloaded',
                'attachment_blocked',
                'attachment_failed'
            )
            ORDER BY d.id
        """).fetchall()

        logging.info(
            "Documents waiting for PDF processing: %s",
            len(documents)
        )

        downloaded = 0
        skipped = 0
        failed = 0
        challenged = 0

        for document in documents:

            expected_path = get_pdf_path(document)

            # Preserve and register an already existing valid PDF.
            if is_valid_pdf(expected_path):

                existing_url = (
                    document["attachment_url"]
                    or document["link"]
                )

                save_attachment_status(
                    conn,
                    document["id"],
                    existing_url,
                    "downloaded",
                    file_path=expected_path
                )

                skipped += 1

                logging.info(
                    "Existing PDF preserved and registered: %s",
                    expected_path.name
                )

                continue

            attempted_url = document["link"]

            try:

                pdf_url = find_pdf_url(document)
                attempted_url = pdf_url

                file_path = download_pdf(
                    document,
                    pdf_url
                )

                save_attachment_status(
                    conn,
                    document["id"],
                    pdf_url,
                    "downloaded",
                    file_path=file_path
                )

                downloaded += 1

                logging.info(
                    "PDF downloaded [%s]: %s -> %s",
                    document["source"],
                    document["title"],
                    file_path.name
                )

            except Exception as error:

                error_message = str(error)

                if error_message.startswith(
                    "blocked_or_challenged:"
                ):

                    status = "blocked_or_challenged"
                    challenged += 1

                else:

                    status = "failed"
                    failed += 1

                save_attachment_status(
                    conn,
                    document["id"],
                    attempted_url,
                    status,
                    error_message=error_message
                )

                logging.warning(
                    "Attachment %s for document ID %s: %s",
                    status,
                    document["id"],
                    error_message
                )

        logging.info(
            "Attachment process completed: "
            "%s downloaded, %s existing PDFs preserved, "
            "%s failed, %s challenged",
            downloaded,
            skipped,
            failed,
            challenged
        )

    finally:
        conn.close()


if __name__ == "__main__":
    run_attachment_downloader()
