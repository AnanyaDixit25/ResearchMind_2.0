import sys
sys.path.insert(0, ".")

print("Checking all components...\n")

# 1. Database
from sqlalchemy import text
from backend.db.connection import engine
with engine.connect() as conn:
    r = conn.execute(text("SELECT COUNT(*) FROM papers"))
    print(f"Database OK — papers table has {r.scalar()} rows")

# 2. ChromaDB
import chromadb
client = chromadb.PersistentClient(path="data/chroma_db")
print(f"ChromaDB OK — version {chromadb.__version__}")

# 3. Sentence Transformers
from sentence_transformers import SentenceTransformer
m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
v = m.encode("hello world")
print(f"Embedding model OK — vector size: {len(v)}")

# 4. Kaggle data
import os
path = "data/arxiv-metadata-oai-snapshot.json"
if os.path.exists(path):
    size = os.path.getsize(path) / (1024**3)
    print(f"Kaggle JSON found — {size:.1f} GB")
else:
    print("Kaggle JSON NOT found — place it in data/ folder")

print("\nAll checks done.")