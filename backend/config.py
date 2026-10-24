from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "data" / "raw"
CHROMA_DB_PATH = BASE_DIR / "data" / "db" / "chroma"
COLLECTION_NAME = "cybersec_kb"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
