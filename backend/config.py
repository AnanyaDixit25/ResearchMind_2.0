from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "researchmind"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"

    KAGGLE_DATA_PATH: str = "data/arxiv-metadata-oai-snapshot.json"
    CHROMA_PATH: str = "data/chroma_db"

    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SUMMARIZATION_MODEL: str = "facebook/bart-large-cnn"

    BM25_TOP_K: int = 100
    SEMANTIC_TOP_K: int = 50
    FINAL_TOP_K: int = 20

    CS_CATEGORIES: List[str] = [
        "cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.NE",
        "cs.RO", "cs.IR", "cs.HC", "cs.DC", "cs.CR",
        "stat.ML", "eess.AS", "eess.IV"
    ]

    @property
    def DATABASE_URL(self):
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

settings = Settings()