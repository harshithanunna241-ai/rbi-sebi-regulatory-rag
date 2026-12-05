
import json
import logging

from fastapi import APIRouter, HTTPException

from app.config import DB_PATH
from app.evaluation.retrieval_evaluator import (
    RESULTS_FILE,
    evaluate_retrieval
)

router = APIRouter(
    prefix="/api",
    tags=["Evaluation and Deployment"]
)


@router.get("/evaluation/report")
def get_evaluation_report():
    """Return the most recently saved retrieval evaluation."""

    if not RESULTS_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="No evaluation report found. Run an evaluation first."
        )

    try:
        with RESULTS_FILE.open("r", encoding="utf-8") as file:
            report = json.load(file)

        return {
            "available": True,
            "report": report
        }

    except (OSError, json.JSONDecodeError) as exc:
        logging.exception("Unable to read evaluation report")

        raise HTTPException(
            status_code=500,
            detail="Unable to read the evaluation report."
        ) from exc


@router.post("/evaluation/run")
def run_evaluation():
    """Execute the existing retrieval evaluation."""

    try:
        report = evaluate_retrieval(top_k=5)

        return {
            "message": "Retrieval evaluation completed.",
            "report": report
        }

    except FileNotFoundError as exc:
        logging.exception("Evaluation input file not found")

        raise HTTPException(
            status_code=503,
            detail="Evaluation embeddings file is not available."
        ) from exc

    except Exception as exc:
        logging.exception("Retrieval evaluation failed")

        raise HTTPException(
            status_code=500,
            detail="Retrieval evaluation failed. Check backend logs."
        ) from exc


@router.get("/deployment/readiness")
def deployment_readiness():
    """Inspect basic deployment prerequisites without claiming production readiness."""

    checks = []

    checks.append({
        "name": "FastAPI application",
        "status": "available",
        "details": "This readiness endpoint is responding."
    })

    database_exists = DB_PATH.exists()

    checks.append({
        "name": "SQLite database",
        "status": "available" if database_exists else "missing",
        "details": (
            "Database file exists."
            if database_exists
            else "Database file was not found."
        )
    })

    embeddings_path = (
        RESULTS_FILE.parent.parent / "raw" /
        "embeddings" / "regulatory_embeddings.json"
    )

    embeddings_exist = embeddings_path.exists()

    checks.append({
        "name": "Retrieval embeddings",
        "status": "available" if embeddings_exist else "missing",
        "details": (
            "Retrieval embeddings file exists."
            if embeddings_exist
            else "Retrieval embeddings file was not found."
        )
    })

    report_exists = RESULTS_FILE.exists()

    checks.append({
        "name": "Evaluation report",
        "status": "available" if report_exists else "missing",
        "details": (
            "A saved retrieval evaluation report exists."
            if report_exists
            else "Run retrieval evaluation to generate a report."
        )
    })

    ready_count = sum(
        1 for check in checks
        if check["status"] == "available"
    )

    return {
        "checks": checks,
        "total_checks": len(checks),
        "available_checks": ready_count,
        "missing_checks": len(checks) - ready_count,
        "readiness": (
            "basic_checks_passed"
            if ready_count == len(checks)
            else "attention_required"
        ),
        "production_ready": False,
        "disclaimer": (
            "These are basic technical checks only. "
            "They do not establish production readiness, "
            "security, scalability, reliability or regulatory compliance."
        )
    }
