from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

EXCEL_PATH = ROOT_DIR / "data" / "raw" / "NexusWorks_Structured_Dataset.xlsx"
DOCS_DIR = ROOT_DIR / "data" / "raw" / "documents"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

EVALUATIONS_PATH = ROOT_DIR / "src" / "decisiongraph" / "evaluations"