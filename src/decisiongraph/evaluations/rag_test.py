import json
import os
from pathlib import Path
from pydantic import BaseModel, Field

from decisiongraph.config import EVALUATIONS_PATH

RAG_TEST_FILE = os.path.join(EVALUATIONS_PATH, "rag_test_questions.jsonl")

class RagTestQuestion(BaseModel):
    question: str
    keywords: list[str]
    reference_answer: str
    category: str

def load_tests() -> list[RagTestQuestion]:
    tests = []
    with open(RAG_TEST_FILE, "r", encoding="utf-8") as f:
        for line in f:
            data = json.loads(line.strip())
            tests.append(RagTestQuestion(**data))
    return tests