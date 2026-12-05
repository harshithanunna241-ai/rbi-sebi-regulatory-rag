
import logging

from app.processing.semantic_search import semantic_search
from app.processing.llm_answer import generate_answer


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def detect_regulator(question):
    """Identify whether the question concerns RBI or SEBI."""

    question_lower = question.lower()

    rbi_keywords = [
        "rbi",
        "reserve bank",
        "repo rate",
        "monetary policy",
        "primary dealer",
        "liquidity adjustment facility"
    ]

    sebi_keywords = [
        "sebi",
        "securities and exchange board",
        "market infrastructure institution",
        "stock exchange",
        "clearing corporation",
        "disaster recovery",
        "business continuity",
        "depository"
    ]

    if any(keyword in question_lower for keyword in rbi_keywords):
        return "RBI"

    if any(keyword in question_lower for keyword in sebi_keywords):
        return "SEBI"

    return None


def ask_regulatory_question(question, top_k=5):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    logging.info("Starting regulatory RAG pipeline")

    regulator = detect_regulator(question)

    logging.info(
        "Detected Regulator: %s",
        regulator or "Not identified"
    )

    if regulator == "RBI":

        retrieved_chunks = semantic_search(
            question,
            top_k=top_k,
            source_filter="RBI",
            document_filter="rbi_1"
        )

    elif regulator == "SEBI":

        question_lower = question.lower()

        is_bcp_dr_question = (
            "business continuity" in question_lower
            or "disaster recovery" in question_lower
        )

        if is_bcp_dr_question:

            logging.info(
                "Applying SEBI BCP/DR document filter"
            )

            retrieved_chunks = semantic_search(
                question,
                top_k=5,
                source_filter="SEBI",
                document_filter="sebi_33"
            )

        else:

            retrieved_chunks = semantic_search(
                question,
                top_k=top_k,
                source_filter="SEBI"
            )

    else:

        retrieved_chunks = semantic_search(
            question,
            top_k=top_k
        )

    if not retrieved_chunks:

        return {
            "question": question,
            "regulator": regulator,
            "answer": (
                "No relevant regulatory documents "
                "were found in the available dataset."
            ),
            "sources": []
        }

    logging.info(
        "Retrieved %s relevant chunks",
        len(retrieved_chunks)
    )

    answer = generate_answer(
        question,
        retrieved_chunks
    )

    sources = []

    for chunk in retrieved_chunks:

        sources.append({
            "source": chunk["source"],
            "document": chunk["document_name"],
            "page": chunk["page_number"],
            "chunk_id": chunk["chunk_id"],
            "similarity_score": round(
                chunk["similarity_score"], 4
            )
        })

    logging.info("Regulatory RAG pipeline completed")

    return {
        "question": question,
        "regulator": regulator,
        "answer": answer,
        "sources": sources
    }


if __name__ == "__main__":

    question = (
        "What measures strengthen business continuity and "
        "disaster recovery for market infrastructure institutions?"
    )

    result = ask_regulatory_question(question)

    print("\nREGULATORY RAG ASSISTANT")
    print("=" * 65)

    print("\nDetected Regulator:")
    print(result["regulator"])

    print("\nQuestion:")
    print(result["question"])

    print("\nGenerated Answer:")
    print(result["answer"])

    print("\nRetrieved Sources:")

    for source in result["sources"]:

        print(
            f"{source['source']} | "
            f"{source['document']} | "
            f"Page {source['page']} | "
            f"Chunk {source['chunk_id']} | "
            f"Similarity {source['similarity_score']}"
        )

    print("\nRAG pipeline execution completed.")
