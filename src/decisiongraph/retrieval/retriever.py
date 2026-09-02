from pathlib import Path
import os
from decisiongraph.config import EMBEDDING_MODEL, PROCESSED_DIR, RAG_TEST_MODEL
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage, convert_to_messages
from langchain_core.documents import Document

from dotenv import load_dotenv


load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

DB_NAME = os.path.join(PROCESSED_DIR, "vector_db")

embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

RETRIEVAL_K = 10

SYSTEM_PROMPT = """
You are a knowledgeable, friendly assistant representing the company NexusWorks.
You are chatting with a user about NexusWorks.
If relevant, use the given context to answer any question.
If you don't know the answer, say so.
Context:
{context}
"""

vectorstore = Chroma(persist_directory=DB_NAME, embedding_function=embeddings)
retriever = vectorstore.as_retriever()

try:
    llm = ChatOpenAI(temperature=0, model_name="nvidia/nemotron-3-ultra-550b-a55b:free", api_key=openrouter_api_key, base_url="https://openrouter.ai/api/v1")
except Exception as e:
    print(f"Error initializing LLM: {e}")
    



def fetch_context(question: str) -> list[Document]:
    """
    Retrieve relevant context documents for a question.
    """
    return retriever.invoke(question, k=RETRIEVAL_K)


def combined_question(question: str, history: list[dict] = []) -> str:
    """
    Combine all the user's messages into a single string.
    """
    prior = "\n".join(m["content"] for m in history if m["role"] == "user")
    return prior + "\n" + question


def answer_question(question: str, history: list[dict] = []) -> tuple[str, list[Document]]:
    """
    Answer the given question with RAG; return the answer and the context documents.
    """
    combined = combined_question(question, history)
    docs = fetch_context(combined)
    context = "\n\n".join(doc.page_content for doc in docs)
    system_prompt = SYSTEM_PROMPT.format(context=context)
    messages = [SystemMessage(content=system_prompt)]
    messages.extend(convert_to_messages(history))
    messages.append(HumanMessage(content=question))
    response = llm.invoke(messages)
    return response.content, docs
