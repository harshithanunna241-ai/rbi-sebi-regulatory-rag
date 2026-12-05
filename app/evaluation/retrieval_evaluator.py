
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

from app.processing.semantic_search import semantic_search
from app.config import RAW_DIR


BASE_DIR = Path(__file__).resolve().parents[2]
RESULTS_DIR = BASE_DIR / "data" / "evaluation"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

RESULTS_FILE = RESULTS_DIR / "retrieval_evaluation.json"

EMBEDDINGS_FILE = RAW_DIR / "embeddings" / "regulatory_embeddings.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


EVALUATION_CASES = [
    {
        "question": "What is the revised RBI policy repo rate?",
        "regulator": "RBI",
        "relevant_documents": ["rbi_1"]
    },
    {
        "question": "What is the revised framework for exit offers when the sponsor of a REIT changes?",
        "regulator": "SEBI",
        "relevant_documents": ["sebi_31"]
    },
    {
        "question": "What approval threshold applies to conversion of a private listed InvIT into a public InvIT?",
        "regulator": "SEBI",
        "relevant_documents": ["sebi_32"]
    },
    {
        "question": "What additional measures strengthen business continuity and disaster recovery for market infrastructure institutions?",
        "regulator": "SEBI",
        "relevant_documents": ["sebi_33"]
    },
    {
        "question": "What technology governance requirements apply to subsidiaries of market infrastructure institutions?",
        "regulator": "SEBI",
        "relevant_documents": ["sebi_34"]
    }
]


def unique_documents(retrieved):
    """Keep document IDs once, preserving retrieval order."""

    seen = set()
    documents = []

    for item in retrieved:
        document = item["document_name"]

        if document not in seen:
            seen.add(document)
            documents.append(document)

    return documents


def precision_at_k(retrieved_documents, relevant_documents, k):
    """Document-level Precision@K."""

    if k <= 0:
        raise ValueError("k must be greater than zero")

    top_documents = retrieved_documents[:k]

    if not top_documents:
        return 0.0

    relevant_count = sum(
        1 for document in top_documents
        if document in relevant_documents
    )

    return relevant_count / len(top_documents)


def recall_at_k(retrieved_documents, relevant_documents, k):
    """Document-level Recall@K."""

    if not relevant_documents:
        return 0.0

    top_documents = retrieved_documents[:k]

    relevant_count = sum(
        1 for document in top_documents
        if document in relevant_documents
    )

    return relevant_count / len(relevant_documents)


def reciprocal_rank(retrieved_documents, relevant_documents):
    """Calculate reciprocal rank of the first relevant document."""

    for rank, document in enumerate(retrieved_documents, start=1):
        if document in relevant_documents:
            return 1.0 / rank

    return 0.0


def evaluate_retrieval(top_k=5):

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero")

    with EMBEDDINGS_FILE.open("r", encoding="utf-8") as file:
        embedding_data = json.load(file)

    dataset_chunks = len(embedding_data["chunks"])

    results = []

    for case in EVALUATION_CASES:

        question = case["question"]
        relevant = case["relevant_documents"]

        logging.info("Evaluating: %s", question)

        retrieved = semantic_search(
            question,
            top_k=top_k,
            source_filter=case["regulator"]
        )

        retrieved_documents = unique_documents(retrieved)

        precision = precision_at_k(
            retrieved_documents, relevant, top_k
        )

        recall = recall_at_k(
            retrieved_documents, relevant, top_k
        )

        mrr = reciprocal_rank(
            retrieved_documents, relevant
        )

        case_result = {
            "question": question,
            "regulator": case["regulator"],
            "expected_documents": relevant,
            "retrieved_documents": retrieved_documents,
            "retrieved_chunk_count": len(retrieved),
            "unique_document_count": len(retrieved_documents),
            "precision_at_k": round(precision, 4),
            "recall_at_k": round(recall, 4),
            "reciprocal_rank": round(mrr, 4)
        }

        results.append(case_result)

        print("\nQuestion:", question)
        print("Expected documents:", relevant)
        print("Retrieved documents:", retrieved_documents)
        print("Retrieved chunks:", len(retrieved))
        print("Precision@K:", case_result["precision_at_k"])
        print("Recall@K:", case_result["recall_at_k"])
        print("Reciprocal Rank:", case_result["reciprocal_rank"])

    count = len(results)

    summary = {
        "evaluation_type": "Document-level retrieval evaluation",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_chunks": dataset_chunks,
        "test_cases": count,
        "top_k": top_k,
        "mean_precision_at_k": round(
            sum(x["precision_at_k"] for x in results) / count, 4
        ),
        "mean_recall_at_k": round(
            sum(x["recall_at_k"] for x in results) / count, 4
        ),
        "mean_reciprocal_rank": round(
            sum(x["reciprocal_rank"] for x in results) / count, 4
        ),
        "results": results
    }

    with RESULTS_FILE.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("CORRECTED RETRIEVAL EVALUATION")
    print("=" * 60)
    print("Dataset chunks:", dataset_chunks)
    print("Test cases:", count)
    print("Mean Precision@K:", summary["mean_precision_at_k"])
    print("Mean Recall@K:", summary["mean_recall_at_k"])
    print("Mean Reciprocal Rank:", summary["mean_reciprocal_rank"])
    print("Results saved to:", RESULTS_FILE)

    return summary


if __name__ == "__main__":
    evaluate_retrieval(top_k=5)
