
import sqlite3
from datetime import datetime, timezone

from app.config import DB_PATH


def get_connection():
    """Create and return a SQLite database connection."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def initialize_database():
    """Create the regulatory documents table."""

    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS regulatory_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            item_id TEXT NOT NULL,
            title TEXT NOT NULL,
            link TEXT NOT NULL,
            summary TEXT,
            published_at TEXT,
            discovered_at TEXT NOT NULL,
            document_type TEXT,
            processing_status TEXT DEFAULT 'discovered',
            UNIQUE(source, item_id)
        )
    """)

    conn.commit()
    conn.close()

    print("Regulatory database initialized successfully.")


def save_document(document):
    """Save a regulatory document and prevent duplicates."""

    conn = get_connection()

    try:
        discovered_at = datetime.now(timezone.utc).isoformat()

        cursor = conn.execute("""
            INSERT OR IGNORE INTO regulatory_documents (
                source,
                item_id,
                title,
                link,
                summary,
                published_at,
                discovered_at,
                document_type,
                processing_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document["source"],
            document["item_id"],
            document["title"],
            document["link"],
            document.get("summary"),
            document.get("published_at"),
            discovered_at,
            document.get("document_type"),
            "discovered"
        ))

        conn.commit()

        return cursor.rowcount > 0

    finally:
        conn.close()
