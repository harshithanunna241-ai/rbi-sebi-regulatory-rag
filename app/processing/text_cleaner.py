
import logging
import re

from app.config import RAW_DIR


INPUT_DIR = RAW_DIR / "extracted_text"
OUTPUT_DIR = RAW_DIR / "cleaned_text"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def clean_text(text):
    """Clean extracted regulatory document text."""

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove null characters
    text = text.replace("\x00", "")

    # Normalize unusual whitespace
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove leading and trailing whitespace
    text = text.strip()

    return text


def run_text_cleaning():
    """Clean all extracted regulatory text files."""

    logging.info("Starting regulatory text cleaning")

    files = sorted(INPUT_DIR.glob("*.txt"))

    logging.info(
        "Text files available: %s",
        len(files)
    )

    successful = 0
    failed = 0

    for input_path in files:

        try:

            original_text = input_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            cleaned = clean_text(original_text)

            if not cleaned:
                raise ValueError("Cleaned text is empty")

            output_path = (
                OUTPUT_DIR / input_path.name
            )

            output_path.write_text(
                cleaned,
                encoding="utf-8"
            )

            successful += 1

            logging.info(
                "Cleaned %s -> %s",
                input_path.name,
                output_path.name
            )

        except Exception:

            failed += 1

            logging.exception(
                "Cleaning failed for %s",
                input_path.name
            )

    logging.info(
        "Text cleaning completed: %s successful, %s failed",
        successful,
        failed
    )


if __name__ == "__main__":
    run_text_cleaning()
