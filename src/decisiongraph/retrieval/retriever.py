from functools import lru_cache
import re

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from decisiongraph.agents.llm_output_schema import LLMInternalResponse
from decisiongraph.config import EMBEDDING_MODEL, PROCESSED_DIR, RAG_MODEL
from decisiongraph.local_model import structured
from decisiongraph.prompts.system.internal_strategy_agent_system_prompt import INTERNAL_STRATEGY_SYSTEM_PROMPT

RETRIEVAL_K = 10


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    return Chroma(
        persist_directory=str(PROCESSED_DIR / "vector_db"),
        embedding_function=HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL),
    )


def fetch_context(
    question: str, k: int = RETRIEVAL_K, *, vectorstore: Chroma | None = None,
) -> list[Document]:
    if vectorstore is None:
        vectorstore = get_vectorstore()
    semantic = vectorstore.similarity_search(question, k=k)
    words = re.findall(r"[a-z0-9]+", question.lower())
    common = {"should", "market", "enter", "nexusworks", "product", "the", "with", "what", "into"}
    phrases = {
        (left, right)
        for left, right in zip(words, words[1:])
        if len(left) >= 3 and len(right) >= 3 and not {left, right} & common
    }
    if not phrases:
        return semantic

    stored = vectorstore.get(include=["documents", "metadatas"])
    exact = {}
    for doc_id, content, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"]):
        name = metadata.get("file_name", "")
        filename = re.findall(r"[a-z0-9]+", name.lower())
        score = len(phrases.intersection(zip(filename, filename[1:])))
        if score:
            rank = (score, -metadata.get("chunk_id", 0))
            if name not in exact or rank > exact[name][0]:
                exact[name] = (rank, Document(id=doc_id, page_content=content, metadata=metadata))
    matches = [doc for _, doc in sorted(exact.values(), reverse=True, key=lambda match: match[0])[:max(1, k - 2)]]
    unique = {doc.id: doc for doc in [*matches, *semantic]}
    return list(unique.values())[:k]


def context_text(docs: list[Document]) -> str:
    return "\n\n".join(
        f"{doc.metadata.get('file_name', 'Internal document')} · chunk "
        f"{doc.metadata.get('chunk_id', '?')}\n{doc.page_content}"
        for doc in docs
    )


def combined_question(question: str, history: list[dict] | None = None) -> str:
    prior = [message["content"] for message in history or [] if message["role"] == "user"]
    return "\n".join([*prior, question])


def answer_question(
    question: str, history: list[dict] | None = None, *, docs: list[Document] | None = None,
) -> LLMInternalResponse:
    combined = combined_question(question, history)
    if docs is None:
        docs = fetch_context(combined)
    if not docs:
        return LLMInternalResponse(
            findings="", cited_documents=[], data_gaps="No internal documents were retrieved.", is_confidential=False,
        )
    prompt = INTERNAL_STRATEGY_SYSTEM_PROMPT.format(context=context_text(docs))
    return structured(RAG_MODEL, LLMInternalResponse, prompt, combined)
