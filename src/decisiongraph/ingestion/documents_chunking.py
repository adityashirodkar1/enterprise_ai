from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(documents, chunk_size=1000, chunk_overlap=200):
    """
    Split LangChain Documents into smaller chunks.
    """

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size,chunk_overlap=chunk_overlap)

    chunks = text_splitter.split_documents(documents)

    # Add chunk IDs
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = index

    return chunks
