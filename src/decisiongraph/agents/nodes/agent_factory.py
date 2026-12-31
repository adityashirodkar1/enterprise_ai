import json
import logging
from typing import Any

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from decisiongraph.agents.decision_graph_state import DecisionGraphState
from decisiongraph.agents.evidence import Evidence, workbook_research
from decisiongraph.agents.llm_output_schema import LLMResponse
from decisiongraph.local_model import LocalModelError, structured

logger = logging.getLogger(__name__)


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any]


class ResearchPlan(BaseModel):
    calls: list[ToolCall] = Field(max_length=4)


def research_sources(tool: str, result: dict) -> list[Evidence]:
    entries = next(
        (result[key] for key in ("articles", "top_projects", "top_papers", "acquisitions") if key in result),
        [result],
    )
    sources = []
    for item in entries[:4]:
        url = item.get("url") or item.get("primary_landing_page") or item.get("source_url")
        if not url and item.get("repo_name"):
            url = f"https://github.com/{item['repo_name']}"
        if not url and item.get("cik"):
            url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{item['cik']}.json"
        title = item.get("title") or item.get("entity_name") or item.get("repo_name") or tool
        sources.append({
            "source": f"{title} · {url}" if url else str(title),
            "excerpt": json.dumps(item, ensure_ascii=False, default=str)[:1800],
        })
    return sources


def build_agent_node(agent_name: str, agent_key: str, output_key: str,
                     system_prompt: str, tools: list[BaseTool], model: str):
    # Search tools accept public search terms. URL resolution and scraping are
    # follow-up operations, so they are not part of the one-round search plan.
    by_name = {tool.name: tool for tool in tools if tool.name not in {
        "resolve_news_article_url", "scrape_web_pages",
    }}
    catalog = {name: tool.args_schema.model_json_schema() for name, tool in by_name.items()}

    def node(state: DecisionGraphState) -> dict:
        assigned = [item["text"] for item in state["sub_questions"] if item["agent"] == agent_key]
        task = "\n".join([state["query"], *assigned])
        evidence: list[Evidence] = []
        gaps = []
        if agent_key == "financial":
            logger.info("[%s] Looking up internal financial and market workbook records", agent_name)
            try:
                internal, _ = workbook_research(task, [])
                evidence.extend(
                    item for item in internal
                    if " · financials · " in item["source"] or " · markets · " in item["source"]
                )
                logger.info("[%s] Found %d relevant internal workbook records", agent_name, len(evidence))
            except (OSError, ValueError) as exc:
                logger.warning("[%s] Workbook lookup failed — %s", agent_name, exc)
                gaps.append(f"Internal workbook lookup failed: {exc}")
        public_evidence: list[Evidence] = []
        try:
            plan = structured(
                model, ResearchPlan,
                f"You plan public Technology / SaaS searches for the {agent_name}. "
                "Choose up to four useful calls from the supplied catalog. Use concise public search terms. "
                "Keep company-internal details out of external queries. SEC tools require public ticker symbols.",
                f"{task}\n\nTool catalog\n{json.dumps(catalog)}", max_tokens=400,
            )
            logger.info("[%s] Planned %d public research calls", agent_name, len(plan.calls))
            seen = set()
            for call in plan.calls:
                signature = (call.name, json.dumps(call.arguments, sort_keys=True))
                tool = by_name.get(call.name)
                if tool is None or signature in seen:
                    reason = "unavailable tool" if tool is None else "duplicate call"
                    logger.info("[%s] Skipping %s (%s)", agent_name, call.name, reason)
                    continue
                seen.add(signature)
                logger.info("[%s] Calling %s with %s", agent_name, call.name, signature[1])
                try:
                    result = tool.invoke(call.arguments)
                except ValueError as exc:
                    logger.warning("[%s] %s failed — %s", agent_name, call.name, exc)
                    gaps.append(f"{call.name}: {exc}")
                    continue
                if not isinstance(result, dict) or result.get("error") or result.get("found") is False:
                    logger.warning("[%s] %s returned no usable result — %s", agent_name, call.name, result)
                    gaps.append(f"{call.name}: {result}")
                    continue
                sources = research_sources(call.name, result)
                logger.info("[%s] %s returned %d source excerpts", agent_name, call.name, len(sources))
                public_evidence.extend(sources)
            evidence.extend(public_evidence)
            if evidence:
                notes = structured(
                    model, LLMResponse, system_prompt,
                    f"{task}\n\nThese captured tool results are the only permitted sources. "
                    f"Use exact source names and identify missing information.\n{json.dumps(evidence, ensure_ascii=False)}",
                    max_tokens=570,
                )
            else:
                logger.info("[%s] Skipping findings generation because no usable evidence was retrieved", agent_name)
                notes = LLMResponse(
                    findings="", references=[], data_gaps="No usable evidence was retrieved.",
                    is_confidential=False,
                )
        except LocalModelError as exc:
            logger.warning("%s could not produce a structured result: %s", agent_name, exc)
            notes = LLMResponse(findings="", references=[], data_gaps=str(exc), is_confidential=False)

        if gaps:
            notes.data_gaps = "\n".join([notes.data_gaps, *gaps])[:1600]
        logger.info("%s collected %d public source excerpts", agent_name, len(public_evidence))
        return {output_key: notes.model_dump(), f"{agent_key}_evidence": public_evidence}

    return node
