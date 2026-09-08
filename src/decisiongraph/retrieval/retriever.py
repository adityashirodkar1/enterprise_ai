from pathlib import Path
import os
from decisiongraph.agents.llm_output_schema import LLMInternalResponse
from decisiongraph.config import CROSS_ENCODER_MODEL, EMBEDDING_MODEL, OPENROUTER_BASE_API, PROCESSED_DIR, RAG_MODEL, RAG_TEST_MODEL
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage, convert_to_messages
from langchain_core.documents import Document
# from langchain_classic.retrievers import ContextualCompressionRetriever
# from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
# from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from dotenv import load_dotenv
from decisiongraph.prompts.system.internal_strategy_agent_system_prompt import INTERNAL_STRATEGY_SYSTEM_PROMPT


load_dotenv(override=True)
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

DB_NAME = os.path.join(PROCESSED_DIR, "vector_db")

embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

RETRIEVAL_K = 10
# BASE_RETRIEVAL_K = 25
# # The number of documents to actually send to the LLM
# RERANK_TOP_K = 5

vectorstore = Chroma(persist_directory=DB_NAME, embedding_function=embeddings)
retriever = vectorstore.as_retriever()
# base_retriever = vectorstore.as_retriever(search_kwargs={"k": BASE_RETRIEVAL_K})
# cross_encoder_model = HuggingFaceCrossEncoder(model_name=CROSS_ENCODER_MODEL)
# reranker = CrossEncoderReranker(model=cross_encoder_model, top_n=RERANK_TOP_K)

# compression_retriever = ContextualCompressionRetriever(
#     base_compressor=reranker, 
#     base_retriever=base_retriever
# )

try:
    llm = ChatOpenAI(temperature=0, model_name=RAG_MODEL, api_key=openrouter_api_key, base_url=OPENROUTER_BASE_API)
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


def answer_question(question: str, history: list[dict] = []) -> LLMInternalResponse:
    combined = combined_question(question, history)

    # Retrieve documents
    docs = fetch_context(combined)
    context = "\n\n".join(doc.page_content for doc in docs)

    # Prepare prompts
    system_prompt = INTERNAL_STRATEGY_SYSTEM_PROMPT.format(context=context)
    messages = [SystemMessage(content=system_prompt)]
    messages.extend(convert_to_messages(history))
    messages.append(HumanMessage(content=question))

    # Bind pydantic model to LLM
    structured_llm = llm.with_structured_output(LLMInternalResponse)

    # Invoke the llm
    response = structured_llm.invoke(messages)
    return response
