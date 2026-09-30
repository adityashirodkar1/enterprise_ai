from typing import Annotated, List, Optional, TypedDict
import operator
from decisiongraph.agents.llm_output_schema import LLMInternalResponse, LLMResponse

class SubQuestion(TypedDict):
    text: str
    agent: str

class DecisionGraphState(TypedDict, total=False):
    # Set once by the entry point / Supervisor.
    query: str
    sub_questions: List[SubQuestion]

    # Fan-in target: one dedicated key per specialist. All four are
    # populated concurrently during the Supervisor's fan-out; the
    # Synthesizer node runs once all edges into it have delivered.
    market_findings: LLMResponse
    financial_findings: LLMResponse
    rnd_findings: LLMResponse
    internal_strategy_findings: LLMInternalResponse

    # Populated by nodes not covered in this module (Synthesizer/Critique),
    # included here so agent nodes type-check against the full state shape.
    critique_notes: List[str]
    revision_count: int
    final_report: Optional[str]
    human_decision: Optional[str]

    investigation_log: Annotated[List[SubQuestion], operator.add]   # append-only across loops
    critique_history: Annotated[List[str], operator.add] 
