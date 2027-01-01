import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from docx import Document as WordDocument
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from decisiongraph.evaluations.rag_eval import score_retrieval
from decisiongraph.evaluations.rag_test import RagTestQuestion
from decisiongraph.ingestion import rag_pipeline
from decisiongraph.ingestion.documents_chunking import chunk_documents
from decisiongraph.retrieval import retriever


class FixtureEmbeddings(Embeddings):
    """Deterministic token features for testing Chroma without model weights."""

    def embed_query(self, text: str) -> list[float]:
        words = set(re.findall(r"\w+", text.lower()))
        return [1.0, *[float(word in words) for word in ("amber", "retention", "travel")]]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]


class RagVectorDBTest(unittest.TestCase):
    def create_index(self) -> Chroma:
        store = Chroma(collection_name=f"rag-test-{uuid4()}", embedding_function=FixtureEmbeddings())
        self.addCleanup(store.delete_collection)
        return store

    def test_chunk_strategies_preserve_source_and_retrieve_boundary_sensitive_fact(self):
        prefix = "A preface about ownership and audit logs."
        fact = "Amber retention lasts exactly ninety days."
        source = Document(
            page_content=f"{prefix}\n{fact}",
            metadata={"file_name": "policy.docx", "document_type": "Strategy"},
        )
        question = RagTestQuestion(
            question="What is amber retention?",
            keywords=[fact],
            reference_answer=fact,
            category="boundary",
        )
        for strategy, expected_coverage in (("recursive", 100.0), ("fixed-width", 0.0), ("sentence-aware", 100.0)):
            with self.subTest(strategy=strategy):
                chunks = chunk_documents([source], 55, 0, strategy=strategy)
                self.assertGreater(len(chunks), 1)
                for position, chunk in enumerate(chunks):
                    self.assertLessEqual(len(chunk.page_content), 55)
                    self.assertEqual(chunk.metadata, {**source.metadata, "chunk_id": position})
                self.assertNotIn("chunk_id", source.metadata)
                index = self.create_index()
                index.add_documents(chunks)
                ranked = retriever.fetch_context(question.question, k=2, vectorstore=index)
                score = score_retrieval(question, ranked, k=2)
                self.assertEqual(score.keyword_coverage, expected_coverage)
                self.assertEqual(score.mrr, expected_coverage / 100)
                self.assertEqual(score.ndcg, expected_coverage / 100)

    def test_filename_boost_and_vector_results_are_deduplicated(self):
        index = self.create_index()
        index.add_documents(
            [
                Document(page_content="An overview of policies.", metadata={"file_name": "Atlas Handbook.docx"}),
                Document(page_content="Amber retention rules.", metadata={"file_name": "Rules.docx"}),
                Document(page_content="Travel policy.", metadata={"file_name": "Travel.docx"}),
            ],
            ids=["handbook", "rules", "travel"],
        )
        question = "Atlas Handbook amber retention"
        self.assertEqual(index.similarity_search(question, k=1)[0].id, "rules")
        results = retriever.fetch_context(question, k=2, vectorstore=index)
        self.assertEqual([result.id for result in results], ["handbook", "rules"])
        result = score_retrieval(RagTestQuestion(
            question=question, keywords=["amber retention", "unavailable evidence"],
            reference_answer="Amber retention rules.", category="ranking",
        ), results, k=2)
        self.assertEqual(result.mrr, 0.25)
        self.assertAlmostEqual(result.ndcg, 0.3154648768)
        self.assertEqual(result.keyword_coverage, 50)

    def test_reingestion_keeps_unchanged_ids_and_removes_stale_chunks(self):
        index = self.create_index()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "NW-STR-Retention.docx"
            document = WordDocument()
            paragraph = document.add_paragraph("Amber retention lasts ninety days.")
            document.save(path)
            with (
                patch.object(rag_pipeline, "DOCS_DIR", Path(directory)),
                patch.object(rag_pipeline, "get_vectorstore", return_value=index),
                patch("builtins.print"),
            ):
                rag_pipeline.main()
                original = index.get(include=[])["ids"]
                self.assertEqual(len(original), 1)
                with patch.object(index, "add_documents", wraps=index.add_documents) as add:
                    rag_pipeline.main()
                    add.assert_not_called()
                self.assertEqual(index.get(include=[])["ids"], original)
                paragraph.text = "Amber retention lasts sixty days."
                document.save(path)
                rag_pipeline.main()
                results = retriever.fetch_context("Amber retention", k=1, vectorstore=index)
                self.assertEqual(index.get(include=[])["ids"], [results[0].id])
                self.assertNotIn(results[0].id, original)
                self.assertIn("sixty days", results[0].page_content)

    def test_empty_index_returns_a_data_gap_without_generation(self):
        index = self.create_index()
        with (
            patch.object(retriever, "get_vectorstore", return_value=index),
            patch.object(retriever, "structured") as generate,
        ):
            result = retriever.answer_question("What is amber retention?")
        self.assertEqual(result.cited_documents, [])
        self.assertEqual(result.data_gaps, "No internal documents were retrieved.")
        generate.assert_not_called()
