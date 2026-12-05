
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.ingestion.database import get_connection
from app.processing.query_embedder import generate_query_embedding
from app.processing.vector_store import RegulatoryVectorStore


router = APIRouter(prefix="/api/policy-impact", tags=["Policy Impact"])

logging.basicConfig(level=logging.INFO)

REVIEW_STATUSES = {
    "potential_impact",
    "no_potential_impact",
    "needs_more_information"
}


class PolicyCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=20, max_length=20000)
    version: str = Field(default="1.0", max_length=50)
    owner: str = Field(default="", max_length=150)
    department: str = Field(default="", max_length=150)


class PolicyReviewRequest(BaseModel):
    assessment: str
    reviewer: str = Field(..., min_length=2, max_length=150)
    review_notes: str = Field(default="", max_length=3000)


class PolicyMatchRequest(BaseModel):
    top_k: int = Field(default=5, ge=1, le=20)
    source: str | None = None


def initialize_policy_impact_tables():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS internal_policies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                version TEXT NOT NULL DEFAULT '1.0',
                owner TEXT DEFAULT '',
                department TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS policy_impact_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id INTEGER NOT NULL,
                chunk_id TEXT NOT NULL,
                document_name TEXT NOT NULL,
                source TEXT NOT NULL,
                page_number INTEGER,
                similarity_score REAL NOT NULL,
                matched_text TEXT NOT NULL,
                assessment TEXT NOT NULL DEFAULT 'needs_more_information',
                reviewer TEXT DEFAULT '',
                review_notes TEXT DEFAULT '',
                reviewed_at TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(policy_id, chunk_id),
                FOREIGN KEY(policy_id) REFERENCES internal_policies(id)
            )
        """)

        conn.commit()
        logging.info("Policy Impact tables initialized")

    finally:
        conn.close()


def validate_source(source):
    if source is None or source.lower() == "all":
        return None

    normalized = source.strip().upper()

    if normalized not in {"RBI", "SEBI"}:
        raise HTTPException(
            status_code=400,
            detail="Source must be RBI, SEBI or all."
        )

    return normalized


@router.post("/policies")
def create_internal_policy(request: PolicyCreateRequest):
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()

    try:
        cursor = conn.execute("""
            INSERT INTO internal_policies (
                title, content, version, owner,
                department, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request.title.strip(),
            request.content.strip(),
            request.version.strip(),
            request.owner.strip(),
            request.department.strip(),
            now,
            now
        ))

        conn.commit()

        return {
            "message": "Internal policy registered.",
            "policy_id": cursor.lastrowid,
            "title": request.title.strip(),
            "created_at": now
        }

    except Exception as error:
        conn.rollback()
        logging.exception("Policy registration failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to register internal policy."
        ) from error

    finally:
        conn.close()


@router.get("/policies")
def list_internal_policies():
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                p.id,
                p.title,
                p.version,
                p.owner,
                p.department,
                p.created_at,
                p.updated_at,
                COUNT(r.id) AS matched_chunks
            FROM internal_policies p
            LEFT JOIN policy_impact_reviews r
                ON p.id = r.policy_id
            GROUP BY p.id
            ORDER BY p.id DESC
        """).fetchall()

        return {
            "items": [dict(row) for row in rows],
            "total": len(rows)
        }

    finally:
        conn.close()


@router.get("/policies/{policy_id}")
def get_internal_policy(policy_id: int):
    conn = get_connection()

    try:
        row = conn.execute("""
            SELECT *
            FROM internal_policies
            WHERE id = ?
        """, (policy_id,)).fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Internal policy not found."
            )

        return dict(row)

    finally:
        conn.close()


@router.post("/policies/{policy_id}/match")
def match_policy_with_regulations(
    policy_id: int,
    request: PolicyMatchRequest
):
    source_filter = validate_source(request.source)

    conn = get_connection()

    try:
        policy = conn.execute("""
            SELECT id, title, content
            FROM internal_policies
            WHERE id = ?
        """, (policy_id,)).fetchone()

        if not policy:
            raise HTTPException(
                status_code=404,
                detail="Internal policy not found."
            )

        policy_content = policy["content"]

    finally:
        conn.close()

    try:
        query_embedding = generate_query_embedding(policy_content)

        vector_store = RegulatoryVectorStore()

        results = vector_store.search(
            query_embedding,
            top_k=len(vector_store.chunks)
        )

        if source_filter:
            results = [
                item for item in results
                if item["source"].upper() == source_filter
            ]

        results = results[:request.top_k]

        conn = get_connection()

        try:
            now = datetime.now(timezone.utc).isoformat()
            saved_matches = []

            for item in results:
                document = conn.execute("""
                    SELECT id, title, link, published_at
                    FROM regulatory_documents
                    WHERE item_id = ?
                """, (item["document_name"],)).fetchone()

                if not document:
                    continue

                conn.execute("""
                    INSERT INTO policy_impact_reviews (
                        policy_id, chunk_id, document_name,
                        source, page_number, similarity_score,
                        matched_text, assessment, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?,
                            'needs_more_information', ?)
                    ON CONFLICT(policy_id, chunk_id)
                    DO UPDATE SET
                        similarity_score = excluded.similarity_score,
                        matched_text = excluded.matched_text
                """, (
                    policy_id,
                    item["chunk_id"],
                    item["document_name"],
                    item["source"],
                    item["page_number"],
                    float(item["similarity_score"]),
                    item["text"],
                    now
                ))

                saved_matches.append({
                    "chunk_id": item["chunk_id"],
                    "document_id": document["id"],
                    "document_name": item["document_name"],
                    "document_title": document["title"],
                    "source": item["source"],
                    "page_number": item["page_number"],
                    "published_at": document["published_at"],
                    "document_url": document["link"],
                    "similarity_score": round(
                        float(item["similarity_score"]), 4
                    ),
                    "matched_text": item["text"]
                })

            conn.commit()

            return {
                "policy_id": policy_id,
                "policy_title": policy["title"],
                "matches": saved_matches,
                "match_count": len(saved_matches),
                "method": "Cosine similarity using existing regulatory embeddings",
                "notice": (
                    "Matches are preliminary research leads, not proof "
                    "of regulatory impact or compliance. Human review "
                    "is required."
                )
            }

        finally:
            conn.close()

    except HTTPException:
        raise

    except Exception as error:
        logging.exception("Policy impact matching failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to compare policy with regulatory documents. "
                   "Check backend logs."
        ) from error


@router.get("/policies/{policy_id}/reviews")
def get_policy_reviews(policy_id: int):
    conn = get_connection()

    try:
        policy = conn.execute(
            "SELECT id FROM internal_policies WHERE id = ?",
            (policy_id,)
        ).fetchone()

        if not policy:
            raise HTTPException(
                status_code=404,
                detail="Internal policy not found."
            )

        rows = conn.execute("""
            SELECT *
            FROM policy_impact_reviews
            WHERE policy_id = ?
            ORDER BY similarity_score DESC
        """, (policy_id,)).fetchall()

        return {
            "policy_id": policy_id,
            "items": [dict(row) for row in rows],
            "total": len(rows)
        }

    finally:
        conn.close()


@router.put("/reviews/{review_id}")
def update_policy_review(
    review_id: int,
    request: PolicyReviewRequest
):
    assessment = request.assessment.strip().lower()

    if assessment not in REVIEW_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Assessment must be potential_impact, "
                "no_potential_impact or needs_more_information."
            )
        )

    conn = get_connection()

    try:
        reviewed_at = datetime.now(timezone.utc).isoformat()

        cursor = conn.execute("""
            UPDATE policy_impact_reviews
            SET assessment = ?,
                reviewer = ?,
                review_notes = ?,
                reviewed_at = ?
            WHERE id = ?
        """, (
            assessment,
            request.reviewer.strip(),
            request.review_notes.strip(),
            reviewed_at,
            review_id
        ))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Policy impact review not found."
            )

        conn.commit()

        return {
            "message": "Policy impact review saved.",
            "review_id": review_id,
            "assessment": assessment,
            "reviewer": request.reviewer.strip(),
            "reviewed_at": reviewed_at
        }

    finally:
        conn.close()
