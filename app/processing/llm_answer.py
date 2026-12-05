import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def generate_answer(question, retrieved_chunks):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if not retrieved_chunks:
        return (
            "No relevant regulatory information was found "
            "in the available documents."
        )

    logging.info(
        "Preparing extractive answer from %s retrieved chunks",
        len(retrieved_chunks)
    )

    answer_parts = [
        "### Evidence-based Answer",
        "",
        "The following regulatory evidence was retrieved "
        "for your question. The text is reproduced from "
        "the available documents."
    ]

    for index, chunk in enumerate(retrieved_chunks, start=1):

        answer_parts.extend([
            "",
            f"### Evidence {index}",
            f"**Regulator:** {chunk['source']}",
            f"**Document:** {chunk['document_name']}",
            f"**Page:** {chunk['page_number']}",
            "",
            chunk["text"].strip()
        ])

    answer_parts.extend([
        "",
        "### Evidence Limitation",
        "This answer contains retrieved document excerpts. "
        "It does not establish whether other regulatory "
        "documents contain additional or amended requirements."
    ])

    logging.info("Extractive regulatory answer prepared")

    return "\n".join(answer_parts)