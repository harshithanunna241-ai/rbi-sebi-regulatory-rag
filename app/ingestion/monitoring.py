
import sqlite3
from datetime import datetime, timezone

from app.config import RSS_FEEDS
from app.ingestion.database import get_connection


def initialize_monitoring_table():
    """Create a table for RBI and SEBI feed monitoring."""

    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feed_monitoring (
                source TEXT PRIMARY KEY,
                feed_url TEXT NOT NULL,
                last_checked_at TEXT,
                last_success_at TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                discovered_count INTEGER DEFAULT 0,
                duplicate_count INTEGER DEFAULT 0,
                filtered_count INTEGER DEFAULT 0,
                error_message TEXT
            )
        """)

        for source, feed_url in RSS_FEEDS.items():
            conn.execute("""
                INSERT OR IGNORE INTO feed_monitoring (
                    source,
                    feed_url,
                    status
                )
                VALUES (?, ?, 'pending')
            """, (source, feed_url))

        conn.commit()

    finally:
        conn.close()


def update_feed_monitoring(
    source,
    status,
    discovered_count=0,
    duplicate_count=0,
    filtered_count=0,
    error_message=None
):
    """Save the latest monitoring result for one feed."""

    now = datetime.now(timezone.utc).isoformat()

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO feed_monitoring (
                source,
                feed_url,
                last_checked_at,
                last_success_at,
                status,
                discovered_count,
                duplicate_count,
                filtered_count,
                error_message
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(source) DO UPDATE SET
                last_checked_at = excluded.last_checked_at,
                last_success_at = CASE
                    WHEN excluded.status = 'success'
                    THEN excluded.last_checked_at
                    ELSE feed_monitoring.last_success_at
                END,
                status = excluded.status,
                discovered_count = excluded.discovered_count,
                duplicate_count = excluded.duplicate_count,
                filtered_count = excluded.filtered_count,
                error_message = excluded.error_message
        """, (
            source,
            RSS_FEEDS[source],
            now,
            now if status == "success" else None,
            status,
            discovered_count,
            duplicate_count,
            filtered_count,
            error_message
        ))

        conn.commit()

    finally:
        conn.close()


def get_feed_monitoring():
    """Return monitoring status for all configured feeds."""

    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                source,
                feed_url,
                last_checked_at,
                last_success_at,
                status,
                discovered_count,
                duplicate_count,
                filtered_count,
                error_message
            FROM feed_monitoring
            ORDER BY source
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()
