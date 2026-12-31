from pydantic import AliasChoices, BaseModel, Field
from typing import List, Literal

class LLMInternalResponse(BaseModel):
    findings: str = Field(description="The detailed response answering the question based ONLY on the context.")
    cited_documents: List[str] = Field(description="Exact titles of the internal documents referenced to build the key findings.")
    data_gaps: str = Field(description="Explicitly state what part of the question could NOT be answered by the context. If none, write 'None'.")
    is_confidential: bool = Field(description="Set to true if any of the referenced documents mention being confidential, draft, or sensitive.")


class LLMResponse(BaseModel):
    findings: str = Field(description="The detailed response answering the question based ONLY on the context.")
    references: List[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("references", "referrences"),
        description="The concrete sources you actually drew on to write 'findings'",
    )
    data_gaps: str = Field(description="Explicitly state what part of the question could NOT be answered. If none, write 'None'.")
    is_confidential: bool = Field(default=False, description="Set to false for public evidence.")


class SupervisorAgentTask(BaseModel):
    agent: Literal["market", "financial", "rnd", "internal_strategy"] = Field(description="The specific specialist agent assigned to this task.")
    text: str = Field(description="The highly detailed, enhanced prompt providing specific instructions, context, and focus areas for the agent.")


class SupervisorPlan(BaseModel):
    in_scope: bool = Field(default=True, description="False only for questions outside Technology / SaaS market intelligence.")
    sub_questions: List[SupervisorAgentTask] = Field(description="List of specific tasks distributed to the specialist agents. Maximum one task per agent.")
