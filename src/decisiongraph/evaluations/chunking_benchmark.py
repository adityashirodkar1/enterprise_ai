"""Compare chunking configurations using isolated Chroma collections."""

import argparse
from statistics import mean

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from decisiongraph.config import DOCS_DIR, EMBEDDING_MODEL
from decisiongraph.evaluations.rag_eval import score_retrieval
from decisiongraph.evaluations.rag_test import load_tests
from decisiongraph.ingestion.documents_chunking import chunk_documents
from decisiongraph.ingestion.documents_loader import load_docx_documents
from decisiongraph.retrieval.retriever import RETRIEVAL_K, fetch_context


CONFIGURATIONS = (
    ("recursive", 1500, 200),
    ("recursive", 600, 100),
    ("fixed-width", 600, 100),
    ("sentence-aware", 600, 100),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=RETRIEVAL_K, help="Number of retrieved chunks")
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be positive")

    documents = sorted(load_docx_documents(DOCS_DIR), key=lambda doc: doc.metadata["file_name"])
    if not documents:
        parser.error(f"No nonempty DOCX documents found in {DOCS_DIR}")
    questions = load_tests()
    if not questions:
        parser.error("The RAG evaluation question file is empty")

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    print(f"{len(questions)} questions, {len(documents)} DOCX files, {EMBEDDING_MODEL}, k={args.k}")
    print(f"| Strategy | Size | Overlap | Chunks | MRR@{args.k} | nDCG@{args.k} | Keyword coverage@{args.k} |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for strategy, size, overlap in CONFIGURATIONS:
        chunks = chunk_documents(documents, size, overlap, strategy=strategy)
        index = Chroma(collection_name=f"chunking-{strategy}-{size}-{overlap}", embedding_function=embeddings)
        try:
            index.add_documents(chunks, ids=[str(chunk.metadata["chunk_id"]) for chunk in chunks])
            scores = [
                score_retrieval(test, fetch_context(test.question, args.k, vectorstore=index), k=args.k)
                for test in questions
            ]
        finally:
            index.delete_collection()
        print(
            f"| {strategy} | {size} | {overlap} | {len(chunks)} | "
            f"{mean(score.mrr for score in scores):.4f} | {mean(score.ndcg for score in scores):.4f} | "
            f"{mean(score.keyword_coverage for score in scores):.1f}% |",
            flush=True,
        )


if __name__ == "__main__":
    main()
