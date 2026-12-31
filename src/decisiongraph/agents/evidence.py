"""Sources and typed relationships for the current decision."""

import json
import re
from collections import Counter
from typing import TypedDict

from decisiongraph.config import EXCEL_PATH
from decisiongraph.ingestion.excel_loader import NexusWorksDataLoader


class Evidence(TypedDict):
    source: str
    excerpt: str


def relevant_rows(rows: list[dict], query: str, limit: int) -> list[dict]:
    terms = set(re.findall(r"[a-z0-9]{4,}", query.lower()))
    terms -= {"should", "what", "with", "from", "this", "nexusworks", "product", "market", "enter", "european"}
    row_words = [
        set(re.findall(r"[a-z0-9]{4,}", " ".join(map(str, row.values())).lower()))
        for row in rows
    ]
    frequency = Counter(word for words in row_words for word in words & terms)
    ranked = []
    for row, words in zip(rows, row_words):
        score = sum(1 / frequency[word] for word in terms & words)
        name = str(row.get("name") or "").lower()
        if name and re.search(rf"\b{re.escape(name)}\b", query.lower()):
            score += 2
        if score:
            ranked.append((score, row))
    return [row for _, row in sorted(ranked, key=lambda match: -match[0])[:limit]]


def workbook_research(query: str, docs: list[Evidence]) -> tuple[list[Evidence], list[dict]]:
    loader = NexusWorksDataLoader(EXCEL_PATH)
    tables = {
        name: json.loads(table.to_json(orient="records", date_format="iso"))
        for name, table in loader.tables.items()
    }
    query = re.sub(r"\b(?:european|europe|eu)\b", "Europe Germany France Netherlands DACH", query, flags=re.I)
    evidence = []
    entities = {}
    selected = set()
    priority = ["products", "financials", "markets", "risks"]
    for table_name in [*priority, *[name for name in tables if name not in priority]]:
        rows = tables[table_name]
        if table_name == "document_entities" or not rows:
            continue
        key = next(iter(rows[0]))
        for row in rows:
            entities[str(row[key])] = dict(
                id=str(row[key]), type=table_name,
                label=next((str(row[field]) for field in (
                    "name", "title", "event", "decision", "category", "account", "account_name", "risk",
                ) if row.get(field)), str(row[key])),
            )
        if table_name == "documents":
            continue
        limit = 3 if table_name in {"financials", "products", "markets"} else 1
        for row in relevant_rows(rows, query, limit):
            row_id = str(row[key])
            selected.add(row_id)
            evidence.append({
                "source": f"{EXCEL_PATH.name} · {table_name} · {row_id}",
                "excerpt": json.dumps(row, ensure_ascii=False)[:900],
            })
    doc_ids = {
        match.group()
        for doc in docs
        if (match := re.search(r"NW-[A-Z]+-\d+", doc.get("source", "")))
    }
    edges = []
    for row in tables["document_entities"]:
        left, right = str(row["document_id"]), str(row["entity_id"])
        if left in entities and right in entities and (left in doc_ids or right in selected):
            edges.append({
                "from": entities[left], "relationship": row["relationship"], "to": entities[right],
                "source": f"{EXCEL_PATH.name} · Document_Entities · {left} / {right}",
            })
    edges.sort(key=lambda edge: (edge["from"]["id"] not in doc_ids, edge["to"]["id"] not in selected))
    return evidence, edges
