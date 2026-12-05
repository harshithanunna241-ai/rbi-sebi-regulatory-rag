
import logging
from pathlib import Path

from pypdf import PdfReader

from app.config import RAW_DIR


PDF_DIR = RAW_DIR / "pdfs"
TEXT_DIR = RAW_DIR / "extracted_text"

TEXT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def extract_pdf_text(pdf_path):
    """Extract text from every page of a PDF."""

    reader = PdfReader(str(pdf_path))

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        extracted_pages.append(
            f"\n--- Page {page_number} ---\n{text}"
        )

    return "\n".join(extracted_pages), len(reader.pages)


def run_pdf_extraction():
    """Extract text from all downloaded PDF documents."""

    logging.info("Starting regulatory PDF text extraction")

    pdf_files = sorted(PDF_DIR.glob("*.pdf"))

    logging.info(
        "PDF files available for extraction: %s",
        len(pdf_files)
    )

    successful = 0
    failed = 0

    for pdf_path in pdf_files:

        try:

            extracted_text, page_count = extract_pdf_text(
                pdf_path
            )

            if not extracted_text.strip():
                raise ValueError("No text could be extracted")

            output_path = (
                TEXT_DIR / f"{pdf_path.stem}.txt"
            )

            output_path.write_text(
                extracted_text,
                encoding="utf-8"
            )

            successful += 1

            logging.info(
                "Extracted %s pages from %s -> %s",
                page_count,
                pdf_path.name,
                output_path.name
            )

        except Exception:

            failed += 1

            logging.exception(
                "Text extraction failed for %s",
                pdf_path.name
            )

    logging.info(
        "PDF extraction completed: %s successful, %s failed",
        successful,
        failed
    )


if __name__ == "__main__":
    run_pdf_extraction()
