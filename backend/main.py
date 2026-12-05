
import logging
from datetime import datetime, timezone
from backend.policy_impact import router as policy_impact_router
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from backend.evaluation import router as evaluation_router

from app.processing.rag_pipeline import ask_regulatory_question
from app.ingestion.database import get_connection
from app.ingestion.monitoring import (
    initialize_monitoring_table,
    get_feed_monitoring
)
from app.ingestion.rss_poller import run_ingestion
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

app = FastAPI(
    title="RBI & SEBI Regulatory RAG API",
    description=(
        "API for RBI and SEBI regulatory research, "
        "document retrieval and lifecycle review."
    ),
    version="1.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.include_router(policy_impact_router)
app.include_router(evaluation_router)

DISCLAIMER = (
    "Research and educational prototype only. "
    "Not for legal, financial, or regulatory compliance decisions."
)

LIFECYCLE_STATUSES = {
    "active",
    "amended",
    "repealed",
    "superseded"
}


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000
    )


class LifecycleCreateRequest(BaseModel):
    document_id: int = Field(..., gt=0)
    lifecycle_status: str
    evidence_url: str = Field(..., min_length=1, max_length=2000)
    reviewer: str = Field(..., min_length=1, max_length=150)
    review_notes: str = Field(default="", max_length=3000)


class LifecycleUpdateRequest(BaseModel):
    lifecycle_status: str
    evidence_url: str = Field(..., min_length=1, max_length=2000)
    reviewer: str = Field(..., min_length=1, max_length=150)
    review_notes: str = Field(default="", max_length=3000)


def initialize_lifecycle_table():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS regulatory_lifecycle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL UNIQUE,
                lifecycle_status TEXT NOT NULL,
                evidence_url TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                review_notes TEXT DEFAULT '',
                verified_at TEXT NOT NULL,
                FOREIGN KEY (document_id)
                    REFERENCES regulatory_documents(id)
            )
        """)
        conn.commit()
        logging.info("Lifecycle table initialized")

    finally:
        conn.close()


@app.on_event("startup")
def startup_event():
    initialize_lifecycle_table()
    initialize_monitoring_table()

def validate_lifecycle_status(status):
    normalized = status.strip().lower()

    if normalized not in LIFECYCLE_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Status must be active, amended, "
                "repealed or superseded."
            )
        )

    return normalized


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Regulatory RAG Backend"
    }


@app.post("/api/ask")
def ask_question(request: AskRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid question."
        )

    try:
        result = ask_regulatory_question(question)

        return {
            "question": question,
            "regulator": result.get("regulator"),
            "answer": result.get("answer", ""),
            "sources": result.get("sources", []),
            "disclaimer": DISCLAIMER
        }

    except Exception as error:
        logging.exception("Failed to process regulatory question")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer. Check backend logs."
        ) from error


@app.get("/api/documents")
def get_documents(
    regulator: str | None = Query(default=None),
    processing_status: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    conditions = []
    parameters = []

    if regulator and regulator.lower() != "all":
        normalized = regulator.strip().upper()

        if normalized not in ["RBI", "SEBI"]:
            raise HTTPException(
                status_code=400,
                detail="Regulator must be RBI or SEBI."
            )

        conditions.append("UPPER(source) = ?")
        parameters.append(normalized)

    if processing_status and processing_status.lower() != "all":
        conditions.append("LOWER(processing_status) = ?")
        parameters.append(processing_status.strip().lower())

    if search and search.strip():
        conditions.append(
            "(title LIKE ? OR summary LIKE ? OR item_id LIKE ?)"
        )
        value = f"%{search.strip()}%"
        parameters.extend([value, value, value])

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    conn = get_connection()

    try:
        total = conn.execute(
            f"SELECT COUNT(*) FROM regulatory_documents {where_clause}",
            parameters
        ).fetchone()[0]

        rows = conn.execute(
            f"""
            SELECT id, source, item_id, title, link,
                   published_at, discovered_at, document_type,
                   processing_status,
                   SUBSTR(COALESCE(summary, ''), 1, 300)
                       AS summary_preview
            FROM regulatory_documents
            {where_clause}
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            parameters + [limit, offset]
        ).fetchall()

        return {
            "items": [dict(row) for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset
        }

    except Exception as error:
        logging.exception("Document retrieval failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve regulatory documents."
        ) from error

    finally:
        conn.close()


@app.get("/api/lifecycle")
def get_lifecycle_records(
    regulator: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200)
):
    conditions = []
    parameters = []

    if regulator and regulator.lower() != "all":
        normalized = regulator.strip().upper()

        if normalized not in ["RBI", "SEBI"]:
            raise HTTPException(
                status_code=400,
                detail="Regulator must be RBI or SEBI."
            )

        conditions.append("UPPER(d.source) = ?")
        parameters.append(normalized)

    if status and status.lower() != "all":
        normalized_status = validate_lifecycle_status(status)
        conditions.append("l.lifecycle_status = ?")
        parameters.append(normalized_status)

    if search and search.strip():
        conditions.append("(d.title LIKE ? OR d.item_id LIKE ?)")
        value = f"%{search.strip()}%"
        parameters.extend([value, value])

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    conn = get_connection()

    try:
        rows = conn.execute(
            f"""
            SELECT
                d.id AS document_id,
                d.source,
                d.item_id,
                d.title,
                d.link,
                d.published_at,
                l.lifecycle_status,
                l.evidence_url,
                l.reviewer,
                l.review_notes,
                l.verified_at
            FROM regulatory_documents d
            LEFT JOIN regulatory_lifecycle l
                ON d.id = l.document_id
            {where_clause}
            ORDER BY d.id DESC
            """,
            parameters
        ).fetchall()

        return {
            "items": [dict(row) for row in rows],
            "total": len(rows),
            "verified": sum(
                1 for row in rows
                if row["lifecycle_status"] is not None
            ),
            "unverified": sum(
                1 for row in rows
                if row["lifecycle_status"] is None
            )
        }

    except Exception as error:
        logging.exception("Lifecycle retrieval failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve lifecycle records."
        ) from error

    finally:
        conn.close()


@app.get("/api/lifecycle/summary")
def lifecycle_summary():
    conn = get_connection()

    try:
        counts = {
            status: 0 for status in LIFECYCLE_STATUSES
        }

        rows = conn.execute("""
            SELECT lifecycle_status, COUNT(*) AS total
            FROM regulatory_lifecycle
            GROUP BY lifecycle_status
        """).fetchall()

        for row in rows:
            counts[row["lifecycle_status"]] = row["total"]

        total_documents = conn.execute(
            "SELECT COUNT(*) FROM regulatory_documents"
        ).fetchone()[0]

        verified = sum(counts.values())

        return {
            "counts": counts,
            "verified": verified,
            "unverified": total_documents - verified,
            "total_documents": total_documents
        }

    finally:
        conn.close()


@app.post("/api/lifecycle")
def create_lifecycle_record(request: LifecycleCreateRequest):
    status = validate_lifecycle_status(request.lifecycle_status)

    conn = get_connection()

    try:
        document = conn.execute(
            "SELECT id FROM regulatory_documents WHERE id = ?",
            (request.document_id,)
        ).fetchone()

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Regulatory document not found."
            )

        timestamp = datetime.now(timezone.utc).isoformat()

        conn.execute("""
            INSERT INTO regulatory_lifecycle (
                document_id, lifecycle_status, evidence_url,
                reviewer, review_notes, verified_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.document_id,
            status,
            request.evidence_url.strip(),
            request.reviewer.strip(),
            request.review_notes.strip(),
            timestamp
        ))

        conn.commit()

        return {
            "message": "Lifecycle review record created.",
            "document_id": request.document_id,
            "lifecycle_status": status,
            "verified_at": timestamp
        }

    except HTTPException:
        raise

    except Exception as error:
        conn.rollback()
        logging.exception("Lifecycle record creation failed")
        raise HTTPException(
            status_code=409,
            detail="Unable to create record. It may already exist."
        ) from error

    finally:
        conn.close()


@app.put("/api/lifecycle/{document_id}")
def update_lifecycle_record(
    document_id: int,
    request: LifecycleUpdateRequest
):
    status = validate_lifecycle_status(request.lifecycle_status)

    conn = get_connection()

    try:
        timestamp = datetime.now(timezone.utc).isoformat()

        cursor = conn.execute("""
            UPDATE regulatory_lifecycle
            SET lifecycle_status = ?,
                evidence_url = ?,
                reviewer = ?,
                review_notes = ?,
                verified_at = ?
            WHERE document_id = ?
        """, (
            status,
            request.evidence_url.strip(),
            request.reviewer.strip(),
            request.review_notes.strip(),
            timestamp,
            document_id
        ))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Lifecycle record not found. Create it first."
            )

        conn.commit()

        return {
            "message": "Lifecycle record updated.",
            "document_id": document_id,
            "lifecycle_status": status,
            "verified_at": timestamp
        }

    except HTTPException:
        raise

    except Exception as error:
        conn.rollback()
        logging.exception("Lifecycle update failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to update lifecycle record."
        ) from error

    finally:
        conn.close()
     
@app.get("/api/monitoring/status")
def monitoring_status():
    """Return the latest RBI and SEBI feed monitoring records."""

    try:
        feeds = get_feed_monitoring()

        return {
            "feeds": feeds,
            "total_feeds": len(feeds),
            "successful_feeds": sum(
                1 for feed in feeds
                if feed["status"] == "success"
            ),
            "failed_feeds": sum(
                1 for feed in feeds
                if feed["status"] == "error"
            ),
            "disclaimer": DISCLAIMER
        }

    except Exception as error:
        logging.exception("Unable to retrieve monitoring status")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve monitoring status."
        ) from error


@app.get("/api/monitoring/summary")
def monitoring_summary():
    """Return aggregate RSS monitoring statistics."""

    try:
        feeds = get_feed_monitoring()

        return {
            "total_feeds": len(feeds),
            "successful_feeds": sum(
                1 for feed in feeds
                if feed["status"] == "success"
            ),
            "failed_feeds": sum(
                1 for feed in feeds
                if feed["status"] == "error"
            ),
            "pending_feeds": sum(
                1 for feed in feeds
                if feed["status"] == "pending"
            ),
            "total_discovered": sum(
                feed["discovered_count"] or 0
                for feed in feeds
            ),
            "total_duplicates": sum(
                feed["duplicate_count"] or 0
                for feed in feeds
            ),
            "total_filtered": sum(
                feed["filtered_count"] or 0
                for feed in feeds
            )
        }

    except Exception as error:
        logging.exception("Unable to retrieve monitoring summary")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve monitoring summary."
        ) from error


@app.post("/api/monitoring/check")
def check_regulatory_feeds():
    """Manually trigger an RBI and SEBI RSS check."""

    try:
        results = run_ingestion()

        return {
            "message": "RSS monitoring check completed.",
            "results": results,
            "feeds": get_feed_monitoring()
        }

    except Exception as error:
        logging.exception("Manual RSS monitoring check failed")
        raise HTTPException(
            status_code=500,
            detail="Manual RSS monitoring check failed."
        ) from error

