from hashlib import sha256

from decisiongraph.config import DOCS_DIR
from decisiongraph.ingestion.documents_chunking import chunk_documents
from decisiongraph.ingestion.documents_loader import load_docx_documents
from decisiongraph.retrieval.retriever import get_vectorstore


def main():
    documents = load_docx_documents(DOCS_DIR)
    if not documents:
        raise ValueError(f"No nonempty DOCX documents found in {DOCS_DIR}")

    chunks = chunk_documents(sorted(documents, key=lambda doc: doc.metadata["file_name"]), 1500, 200)
    vectorstore = get_vectorstore()
    existing = set(vectorstore.get(include=[])["ids"])
    pending = {}
    for chunk in chunks:
        digest = sha256(
            f"{chunk.metadata['file_name']}\n{chunk.metadata['chunk_id']}\n{chunk.page_content}".encode()
        ).hexdigest()
        pending[digest] = chunk

    added = [key for key in pending if key not in existing]
    for offset in range(0, len(added), 100):
        batch = added[offset:offset + 100]
        vectorstore.add_documents([pending[key] for key in batch], ids=batch)
    stale = sorted(existing - pending.keys())
    for offset in range(0, len(stale), 100):
        vectorstore.delete(ids=stale[offset:offset + 100])
    print(f"Indexed {len(chunks)} chunks from {len(documents)} documents ({len(added)} added, {len(stale)} removed).")


if __name__ == "__main__":
    main()
