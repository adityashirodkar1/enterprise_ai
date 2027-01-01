from langchain_text_splitters import RecursiveCharacterTextSplitter


CHUNK_SEPARATORS = {
    "recursive": None,
    "fixed-width": [""],
    "sentence-aware": [r"(?<=[.!?])\s+", "\n", " ", ""],
}


def chunk_documents(documents, chunk_size=1000, chunk_overlap=200, *, strategy="recursive"):
    """Split documents and preserve source metadata for retrieval."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=CHUNK_SEPARATORS[strategy],
        is_separator_regex=strategy == "sentence-aware",
    )

    chunks = text_splitter.split_documents(documents)

    # Add chunk IDs
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = index

    return chunks
