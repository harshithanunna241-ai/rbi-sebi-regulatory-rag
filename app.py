
import streamlit as st
import logging

from app.processing.rag_pipeline import ask_regulatory_question


st.set_page_config(
    page_title="Regulatory RAG Assistant",
    page_icon="⚖️",
    layout="wide"
)

st.title("⚖️ RBI & SEBI Regulatory RAG Assistant")

st.markdown(
    """
    Ask questions about RBI and SEBI regulatory documents.

    This research prototype retrieves relevant document passages
    and generates source-grounded answers using a local language model.
    """
)

st.warning(
    "Research and educational prototype only. "
    "Not for legal, financial, or regulatory compliance decisions."
)

with st.sidebar:
    st.header("About the Assistant")
    st.write("**Regulators:** RBI and SEBI")
    st.write("**Retrieval:** Semantic search")
    st.write("**Embeddings:** nomic-embed-text")
    st.write("**Language model:** qwen2.5:3b")
    st.write("**Vector storage:** Local JSON")

    st.divider()

    st.caption(
        "Answers are limited to documents currently "
        "available in the local dataset."
    )


st.subheader("Ask a Regulatory Question")

question = st.text_area(
    "Enter your question",
    placeholder=(
        "Example: What is the latest RBI repo rate?"
    ),
    height=110
)

if st.button("Generate Answer", type="primary"):

    if not question.strip():

        st.warning("Please enter a question.")

    else:

        with st.spinner(
            "Searching regulatory documents and generating answer..."
        ):

            try:

                result = ask_regulatory_question(question)

                st.success("Answer generated successfully.")

                st.subheader("Detected Regulator")

                st.write(
                    result["regulator"] or "Not identified"
                )

                st.subheader("Generated Answer")

                st.markdown(result["answer"])

                st.subheader("Retrieved Sources")

                if result["sources"]:

                    for index, source in enumerate(
                        result["sources"],
                        start=1
                    ):

                        with st.expander(
                            f"Source {index}: "
                            f"{source['document']} "
                            f"| Page {source['page']}"
                        ):

                            st.write(
                                "**Regulator:**",
                                source["source"]
                            )

                            st.write(
                                "**Document:**",
                                source["document"]
                            )

                            st.write(
                                "**Page:**",
                                source["page"]
                            )

                            st.write(
                                "**Chunk ID:**",
                                source["chunk_id"]
                            )

                            st.write(
                                "**Similarity score:**",
                                source["similarity_score"]
                            )

                else:

                    st.info("No source documents were retrieved.")

            except Exception as error:

                logging.exception(
                    "Error while generating regulatory answer"
                )

                st.error(
                    "Unable to generate an answer. "
                    "Check that Ollama is running and "
                    "the required models are available."
                )

                st.caption(str(error))


st.divider()

st.caption(
    "RBI & SEBI Regulatory RAG Assistant | "
    "Research Prototype | Local Execution"
)
