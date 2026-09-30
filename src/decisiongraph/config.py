from pathlib import Path

# Paths
ROOT_DIR = Path(__file__).resolve().parents[2]

EXCEL_PATH = ROOT_DIR / "data" / "raw" / "NexusWorks_Structured_Dataset.xlsx"
DOCS_DIR = ROOT_DIR / "data" / "raw" / "documents"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

EVALUATIONS_PATH = ROOT_DIR / "src" / "decisiongraph" / "evaluations"

# Models
RAG_TEST_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
RAG_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
FINANCIAL_AGENT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
MARKET_AGENT_MODEL = "dots-studio/dots-3-note-preview:free"
RND_AGENT_MODEL = "dots-studio/dots-3-note-preview:free"
SUPERVISOR_AGENT_MODEL = "nvidia/nemotron-3-super-120b-a12b:free"
SYNTHESISOR_AGENT_MODEL = "nvidia/nemotron-3-super-120b-a12b:free"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CROSS_ENCODER_MODEL = "BAAI/bge-reranker-base"

# URLS
OPENROUTER_BASE_API = "https://openrouter.ai/api/v1"
GITHUB_SEARCH_REPOS_URL = "https://api.github.com/search/repositories"
OPENALEX_API_BASE = "https://api.openalex.org/works"
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"

# User
DEFAULT_USER_AGENT = "DecisionGraphAI/1.0 (mailforcoding86@gmail.com)"
USER_EMAIL = "mailforcoding86@gmail.com"

# Values
MAX_REVISIONS = 2