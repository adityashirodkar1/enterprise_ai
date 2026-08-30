from typing import Annotated, TypedDict, List, Dict, Any
from operator import add

class InternalStrategyState(TypedDict):
    question: str                   # Original business question
    sub_claims: List[str]           # decompose question
    iteration: int 
    max_iterations: int
    search_queries: List[str]       # queries to run this iteration
    retrieved_chunks: List[dict]    # raw hits: {chunk_id, text, metadata, distance}
    entity_hits: List[dict]         # docs found via Document_Entities graph
    resolved_evidence: List[dict]   # chunks + supersession_status/superseded_by
    conflicts: List[dict]           # [{document_id_a, document_id_b, nature_of_conflict}]
    sufficiency: Dict               # {"sufficient": bool, "per_claim": [...], "missing_queries": [...]}
    final_report: str
    citations: List[str]            # document_ids actually referenced in the report
    trace: List[str] # diagnostics (handy for the eval harness against Ground_Truth