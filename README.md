# DecisionGraph AI

DecisionGraph AI is a local-first, multi-agent LLM application for Technology and SaaS business decisions. It combines retrieval-augmented generation (RAG) over NexusWorks documents, structured workbook records, and public research to produce a cited recommendation. An evidence verification step checks the draft before a human reviewer can approve it, reject it, or request a revision.

**NexusWorks is a fictional company I created for this project.** All of its internal documents and workbook records are synthetic data created for the demo. The public research integrations query real external sources.

## Architecture

```mermaid
flowchart TB
    UI["React + Vite workspace"] <-->|"Submit, poll, review"| API["FastAPI"]
    CLI["Python CLI"] <-->|"Run and resume"| Graph["LangGraph StateGraph"]
    API <--> Graph
    CLI --- SQLite[("SQLite checkpoints")]
    API --- Memory[("In-memory web checkpoint")]
    Graph --> Supervisor["Qwen supervisor and specialist routing"]
    Supervisor --> Specialists["Market, Financial, R&D, Internal Strategy"]
    Public["Google News, Wikidata, SEC EDGAR, GitHub, OpenAlex"] --> Specialists
    Index[("Chroma vector database")] --> Specialists
    Specialists --> Synthesis["Gemma report synthesis"]
    Workbook[("NexusWorks XLSX records and relationships")] --> Specialists
    Workbook --> Synthesis
    Synthesis --> Verify["Gemma evidence verification"]
    Verify --> Review{"Human review"}
    Review -->|"Revision with feedback"| Supervisor
    Review -->|"Approve or reject"| Final["Final decision and cited report"]
```

Mermaid sources are in [docs/diagrams](docs/diagrams). See the [system architecture](docs/diagrams/architecture.mmd), [LangGraph node and edge graph](docs/diagrams/node_edge_graph.mmd), [browser and review sequence](docs/diagrams/conversational_flow.mmd), and [RAG and evaluation graph](docs/diagrams/rag_vector_db.mmd).

## LLM and GenAI engineering

| Capability | Implementation |
| --- | --- |
| Agentic orchestration | A typed LangGraph StateGraph uses conditional routing and dynamic fan-out with `Send` to dispatch one to four specialists. Their findings feed a shared synthesis and verification path. |
| Local LLM inference | Qwen3-4B-Instruct-2507 handles planning, specialist research, and internal RAG answers. Gemma 4 E2B handles synthesis, verification, and optional answer evaluation. A separate Hugging Face Transformers and PyTorch worker loads local checkpoints, applies chat templates, uses greedy decoding, and supports CPU and CUDA. |
| Prompt engineering and structured outputs | Role-specific system prompts, tool argument schemas, and Pydantic-validated JSON define plans, tool calls, findings, claims, citations, and reviewer outputs. The model adapter retries once when a structured response fails validation. |
| Tool calling and external evidence | Market research uses Google News RSS and Wikidata/SPARQL. Financial research uses SEC EDGAR and workbook records. R&D research uses GitHub repository signals and OpenAlex publications. Article URL resolution and page extraction are available through the market tooling. Public tool plans limit and deduplicate calls. |
| Document RAG and vector search | DOCX ingestion extracts paragraphs and tables with `python-docx`. LangChain splits documents while retaining source metadata. Sentence Transformers generates dense `all-MiniLM-L6-v2` embeddings stored in persistent Chroma. Incremental indexing uses content-derived IDs and removes stale chunks. |
| Retrieval and grounding | The retriever combines top-k vector similarity with exact filename phrase matches, deduplicates by Chroma record ID, and passes source-labeled excerpts to Qwen. Empty retrieval returns an explicit evidence gap. |
| Structured data and relationships | Pandas and openpyxl load the NexusWorks workbook. Relevance ranking selects records, and the document-entity sheet joins retrieved documents and selected entities into typed relationships for the evidence view. |
| Citation verification | Synthesis assigns source IDs to excerpts and produces candidate claims. Verification checks citation IDs, asks Gemma to assess support and conflicting evidence, and defers recommendations when required evidence is missing. |
| Human-in-the-loop review | LangGraph `interrupt()` and `Command(resume=...)` support approval, rejection, and up to two feedback-driven revisions. The CLI persists threads in SQLite so a reviewer can resume later. |
| Serving and observability | FastAPI and Uvicorn serve a local React/Vite workspace with stage timings, tool activity, evidence excerpts, workbook relationships, and Markdown export. The CLI logs workflow stages, model responses, validation attempts, and review decisions. `langgraph.json` registers the graph for LangGraph development tooling. |
| RAG evaluation | Retrieval scoring uses Mean Reciprocal Rank (MRR), normalized Discounted Cumulative Gain (nDCG), and keyword coverage. The Gradio dashboard also offers LLM-as-a-judge scoring for accuracy, completeness, and relevance against reference answers. |

Local Jupyter notebooks in `notebooks/` cover data preprocessing, supervisor and specialist prototyping, internal RAG, and the public research integrations.

## External research sources

The specialists query these public sources during an investigation. The evidence view records the source URL when the provider returns one or the integration can derive it.

| Source | How DecisionGraph uses it | Reference |
| --- | --- | --- |
| Google News | RSS search for market developments, competitor activity, and relevant articles. | [Google News](https://news.google.com/) · [RSS client](src/decisiongraph/integrations/news_market_events_client.py) |
| Wikidata | SPARQL queries for company profiles and acquisition relationships. | [Wikidata Query Service](https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service) |
| SEC EDGAR | Public company ticker lookup and XBRL company facts for financial analysis. | [SEC EDGAR data APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) |
| GitHub | Repository search for developer adoption signals such as stars and forks. | [GitHub repository search API](https://docs.github.com/en/rest/search/search#search-repositories) |
| OpenAlex | Searches scholarly works by topic and publication date for R&D evidence. | [OpenAlex API reference](https://help.openalex.org/api/) |

### Licenses and reuse

- Qwen3-4B-Instruct-2507, Gemma 4 E2B IT, and all-MiniLM-L6-v2 are listed as Apache-2.0 by their publishers. The project downloads the weights locally. If you redistribute model files, follow the license's requirements for the license text and applicable notices. [Qwen](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/main/LICENSE) · [Gemma](https://huggingface.co/google/gemma-4-E2B-it) · [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) · [Apache-2.0 redistribution terms](https://www.apache.org/licenses/LICENSE-2.0)
- The workspace uses `lucide-react` for UI icons. Preserve the package's license notices when distributing a build that bundles those icons. [Lucide license](https://lucide.dev/license)
- For public demos, use aggregate metrics, your own summaries, and links to original sources. Publish source excerpts, article images, or full papers only when the rights holder's license or permission covers that use. OpenAlex metadata and Wikidata structured data have their own reuse terms. [Google terms on third-party content](https://policies.google.com/terms) · [OpenAlex data terms](https://help.openalex.org/api/) · [Wikidata licensing](https://www.wikidata.org/wiki/Wikidata:Licensing)
- Keep source datasets, model weights, and generated reports with evidence excerpts local. Git ignores the corpus, vector index, evaluation JSONL, local model files, and the workspace's default report export.

## Run locally

Use Python 3.12 or 3.13 with `uv`. The application expects the local DOCX corpus under `data/raw/documents/` and the workbook at `data/raw/NexusWorks_Structured_Dataset.xlsx`. These datasets and the processed index are excluded from Git.

### Local LLM inference

DecisionGraph runs downloaded Hugging Face checkpoints locally through a Python subprocess using Transformers and PyTorch. Qwen handles planning, specialist research, and internal RAG answers. Gemma handles synthesis, evidence verification, and optional RAG answer judging. The worker loads the tokenizer and model weights from disk with `local_files_only=True`, applies the model's chat template, and generates on CPU or CUDA. [Qwen3-4B-Instruct-2507 model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) · [Gemma 4 E2B IT model card](https://huggingface.co/google/gemma-4-E2B-it) · [Python inference worker](src/decisiongraph/local_model_worker.py)

The default runtime uses `C:/local-llm/.venv/Scripts/python.exe` and reads checkpoints from `C:/local-llm/models/qwen` and `C:/local-llm/models/gemma`. Set `DECISIONGRAPH_LOCAL_RUNTIME` to change the runtime root and `DECISIONGRAPH_LOCAL_PYTHON` to point to another Python executable. Ingestion loads MiniLM separately and uses the local Hugging Face cache or downloads the embedding weights on first use. Public research calls require network access. [MiniLM embedding model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)

For a fresh setup, download the Qwen and Gemma checkpoints into the default runtime directories with the Hugging Face Hub Python client.

```powershell
uv sync --locked
@'
from huggingface_hub import snapshot_download

snapshot_download("Qwen/Qwen3-4B-Instruct-2507", local_dir="C:/local-llm/models/qwen")
snapshot_download("google/gemma-4-E2B-it", local_dir="C:/local-llm/models/gemma")
'@ | uv run --locked python -
```

### Run the CLI

```powershell
uv run --locked python -m decisiongraph.ingestion.rag_pipeline
uv run --locked python main.py
uv run --locked python main.py --resume <thread-id>
```

Rerun ingestion after changing the DOCX corpus. The CLI writes checkpoints to `data/processed/decision_checkpoints.sqlite3` and logs to `data/processed/decisiongraph.log`. Logs can include internal excerpts quoted by the models.

### React workspace

```powershell
npm ci --prefix web
npm run build --prefix web
uv run --locked python -m decisiongraph.web
```

Open `http://127.0.0.1:8000` and submit a question. Open a stage to see its assignments and progress, then use the report and Evidence tab during review. The workspace is single-user and retains one investigation in memory. Download the report before starting a new investigation or stopping the server. For frontend development, keep FastAPI running and use `npm run dev --prefix web` to serve Vite on port 5173.

## RAG and vector database testing

```mermaid
flowchart LR
    DOCX["DOCX paragraphs and tables"] --> Chunks["Recursive, fixed-width, or sentence-aware chunking"]
    Chunks --> MiniLM["MiniLM dense embeddings"]
    MiniLM --> Chroma[("Chroma collection")]
    Question["Question"] --> Retrieval["Top-k vector search + filename matching"]
    Chroma --> Retrieval
    Retrieval --> Answer["Production: source-labeled Qwen context"]
    Retrieval --> Eval["Benchmark: MRR, nDCG, keyword coverage"]
    Labels["Reference keywords"] --> Eval
```

All **four tests passed** in the [vector database regression suite](tests/test_rag_vector_db.py). The suite uses ephemeral Chroma collections and deterministic fixture embeddings to cover chunk boundaries and source metadata across the three strategies, vector ranking with filename boosting and deduplication, repeat ingestion with stale chunk removal, and the empty-index evidence gap.

```powershell
uv run --locked python -m unittest discover -s tests -p test_rag_vector_db.py -v
```

### Chunking benchmark

The retrieval-only benchmark compares four configurations on **150 labeled questions and 73 DOCX files**. Each configuration uses the same MiniLM embedding model, top-10 retriever, and question set in a fresh Chroma collection. The production index is excluded from the benchmark.

| Strategy | Size (chars) | Overlap (chars) | Chunks | MRR@10 | nDCG@10 | Keyword coverage@10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Recursive (production) | 1,500 | 200 | 84 | **0.4018** | **0.4332** | **56.5%** |
| Recursive | 600 | 100 | 196 | 0.3463 | 0.3754 | 50.8% |
| Fixed-width | 600 | 100 | 181 | 0.3504 | 0.3817 | 51.5% |
| Sentence-aware | 600 | 100 | 183 | 0.3401 | 0.3697 | 49.9% |

![RAG retrieval metrics by chunking strategy](docs/diagrams/benchmark_rag_chunking.png)

The production configuration led all three metrics on this corpus. Each score is averaged per question. MRR uses the rank of the first case-insensitive substring match for each keyword. nDCG uses binary keyword matches and normalizes against the same observed matches sorted first. Coverage is the share of reference keywords retrieved. Larger chunks can expose more text at the same k.

The command reads the local corpus and the existing `src/decisiongraph/evaluations/rag_test_questions.jsonl`. The JSONL is excluded from Git and expects `question`, `keywords`, `reference_answer`, and `category` fields. With those files in place, run the benchmark or launch the evaluation dashboard.

```powershell
uv run --locked python -m decisiongraph.evaluations.chunking_benchmark --k 10
uv run --locked python -m decisiongraph.evaluations.rag_evaluator
```

### Recorded workflow benchmark

The existing local workflow benchmark used **39 business questions**. The supervisor matched the exact expected specialist set on **32 of 39 (82.1%)**. **34 of 39 (87.2%)** reached human review with at least one claim marked supported by the verifier. The other five exited at scope routing even though all questions were intended to be in scope.

| Expected route | Exact matches | Reached review with supported claims |
| --- | ---: | ---: |
| Internal Strategy | 8/9 | 8/9 |
| Financial | 8/9 | 8/9 |
| Market | 5/7 | 6/7 |
| R&D | 4/7 | 5/7 |
| Cross-functional | 7/7 | 7/7 |

Median workflow time was **646.8 seconds** from the completed supervisor plan to review or exit, including inference queueing in the benchmark workload. Across 28 reference-signal checks, 13 matched in specialist findings and eight matched in the report's supported-claims section. The checks used text matching, and supported-claim counts reflect the automated verifier's judgments.

![Exact supervisor routing by expected specialist group](docs/diagrams/benchmark_routing.png)

[Workflow outcomes](docs/diagrams/benchmark_workflow.png) · [Workflow latency](docs/diagrams/benchmark_latency.png). The local `tests/test_results.xlsx` records the methodology, per-question results, source excerpts, and stage timings.
