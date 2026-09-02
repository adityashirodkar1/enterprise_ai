from pathlib import Path
from docx import Document
from langchain_core.documents import Document as LangchainDocument

def get_docx_files(directory: str):
    """
    Return all .docx files from the given directory.
    """
    directory_path = Path(directory)
    return list(directory_path.glob("*.docx"))


def extract_docx_content(file_path: str):
    """
    Extract paragraphs and tables from a Word document.
    """

    doc = Document(file_path)
    content = []

    # Extract paragraphs
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            content.append(text)

    # Extract tables
    for table in doc.tables:
        for row in table.rows:
            row_data = [
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            ]
            if row_data:
                content.append(" | ".join(row_data))

    return "\n".join(content)


def load_docx_documents(directory: str):
    """
    Load all DOCX documents and convert them into
    LangChain Document objects.
    """

    documents = []
    docx_files = get_docx_files(directory)

    for file_path in docx_files:
        text = extract_docx_content(file_path)
        if not text.strip():
            continue

        doc_type = get_doc_type(file_path.name)

        metadata = {
            "source": str(file_path),
            "file_name": file_path.name,
            "document_type": doc_type,
        }

        document = LangchainDocument(
            page_content=text,
            metadata=metadata,
        )

        documents.append(document)

    return documents


def get_doc_type(file_name: str):
    if "COM" in file_name:
        return "Communication"
    if "ENG" in file_name:
        return "Engineering"
    if "PRD" in file_name:
        return "Product"
    if "SLS" in file_name:
        return "Sales"
    if "STR" in file_name:
        return "Strategy"
    if "EXE" in file_name:
        return "Executive"
    if "MKT" in file_name:
        return "Marketing"
    if "HR" in file_name:
        return "HR"
    if "FIN" in file_name:
        return "Finance"
    if "LEG" in file_name:
        return "Legal"

    return "Miscellaneous"