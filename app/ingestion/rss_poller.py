
import feedparser
import hashlib
import logging
import requests
import certifi

from urllib.parse import urlsplit, urlunsplit

from app.config import RSS_FEEDS, USER_AGENT
from app.ingestion.database import save_document
from app.ingestion.monitoring import update_feed_monitoring


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def normalize_url(url):
    """Normalize URLs by removing fragments."""

    if not url:
        return ""

    parts = urlsplit(url)
    path = parts.path

    if path.startswith("https://www.sebi.gov.in/"):
        path = path.replace(
            "https://www.sebi.gov.in/",
            "",
            1
        )

    return urlunsplit((
        parts.scheme,
        parts.netloc,
        path,
        parts.query,
        ""
    ))


def generate_item_id(entry):
    """Generate a unique identifier for an RSS entry."""

    if entry.get("id"):
        return entry.get("id")

    link = normalize_url(entry.get("link", ""))

    if link:
        return link

    unique_text = (
        entry.get("title", "") +
        entry.get("published", "")
    )

    return hashlib.sha256(
        unique_text.encode("utf-8")
    ).hexdigest()


def classify_sebi_document(entry):
    """Preliminary SEBI document classification."""

    title = entry.get("title", "").lower()
    link = normalize_url(
        entry.get("link", "")
    ).lower()

    if "/legal/circulars/" in link:
        return "circular"

    if "circular" in title:
        return "circular"

    if "order" in title:
        return "order"

    return "other"


def get_publication_date(entry):
    """Extract RSS publication date."""

    return entry.get("published") or None


def process_feed(source, feed_url):
    """Download, parse and save documents from one feed."""

    logging.info("Checking %s RSS feed", source)

    response = requests.get(
        feed_url,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
        verify=certifi.where()
    )

    response.raise_for_status()

    feed = feedparser.parse(response.content)

    if feed.bozo and not feed.entries:
        raise ValueError(
            f"RSS parsing failed: {feed.bozo_exception}"
        )

    if not feed.entries:
        raise ValueError(
            "Feed returned no entries; successful polling not verified."
        )

    if feed.bozo:
        logging.warning(
            "%s feed has parsing warnings: %s",
            source,
            feed.bozo_exception
        )

    discovered_count = 0
    duplicate_count = 0
    filtered_count = 0

    for entry in feed.entries:

        title = entry.get(
            "title",
            "Untitled document"
        )

        link = normalize_url(
            entry.get("link", "")
        )

        summary = entry.get("summary", "")

        document_type = None

        if source == "SEBI":

            document_type = classify_sebi_document(entry)

            if document_type != "circular":
                filtered_count += 1
                continue

        item_id = generate_item_id(entry)

        document = {
            "source": source,
            "item_id": item_id,
            "title": title,
            "link": link,
            "summary": summary,
            "published_at": get_publication_date(entry),
            "document_type": document_type
        }

        inserted = save_document(document)

        if inserted:
            discovered_count += 1

            logging.info(
                "NEW DOCUMENT [%s]: %s",
                source,
                title
            )
        else:
            duplicate_count += 1

    logging.info(
        "%s: %s new documents, %s duplicates, %s filtered",
        source,
        discovered_count,
        duplicate_count,
        filtered_count
    )

    return {
        "discovered_count": discovered_count,
        "duplicate_count": duplicate_count,
        "filtered_count": filtered_count
    }


def run_ingestion():
    """Run RSS ingestion and record monitoring status."""

    logging.info("Starting regulatory RSS ingestion")

    results = {}

    for source, feed_url in RSS_FEEDS.items():

        try:
            result = process_feed(source, feed_url)

            update_feed_monitoring(
                source=source,
                status="success",
                discovered_count=result["discovered_count"],
                duplicate_count=result["duplicate_count"],
                filtered_count=result["filtered_count"]
            )

            results[source] = {
                "status": "success",
                **result
            }

        except Exception as exc:

            error_message = str(exc)[:1000]

            logging.exception(
                "Error while processing %s feed",
                source
            )

            try:
                update_feed_monitoring(
                    source=source,
                    status="error",
                    error_message=error_message
                )
            except Exception:
                logging.exception(
                    "Could not save monitoring status for %s",
                    source
                )

            results[source] = {
                "status": "error",
                "error": error_message
            }

    logging.info("Regulatory RSS ingestion completed")

    return results
