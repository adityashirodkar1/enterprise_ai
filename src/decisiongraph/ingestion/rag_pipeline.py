import os
from decisiongraph.config import DOCS_DIR, EMBEDDING_MODEL, PROCESSED_DIR
from decisiongraph.ingestion.documents_loader import load_docx_documents
from decisiongraph.ingestion.documents_chunking import chunk_documents
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

def main():
    documents = load_docx_documents(DOCS_DIR)
    chunks = chunk_documents(documents, 1500, 200)

    db_name = os.path.join(PROCESSED_DIR, "vector_db")

    if os.path.exists(db_name):
        Chroma(persist_directory=db_name, embedding_function=embeddings).delete_collection()

    vectorstore = Chroma.from_documents(documents=chunks, embedding=embeddings, persist_directory=db_name)
    print(f"Vectorstore created with {vectorstore._collection.count()} documents")


if __name__ == "__main__":
    main()