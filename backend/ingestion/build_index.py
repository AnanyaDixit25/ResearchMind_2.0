"""
Builds BM25 index + ChromaDB semantic index on loaded papers.
Run once after load_kaggle.py: python -m backend.ingestion.build_index
"""

import sys
sys.path.insert(0, ".")

import os
import pickle
import numpy as np
from tqdm import tqdm
from sqlalchemy import text

from backend.db.connection import engine
from backend.config import settings

# ── Config ───────────────────────────────────────────────────────────────────
CHROMA_PATH     = "data/chroma_db"
BM25_PATH       = "data/bm25_index.pkl"
IDS_PATH        = "data/paper_ids.pkl"
EMBED_BATCH     = 64       # embed 64 abstracts at a time — safe for CPU
MAX_PAPERS      = 200000   # index most recent 200K papers for speed
                           # (enough for excellent search quality)

def build_indexes():
    print("\n" + "="*55)
    print("  ResearchMind — Index Builder")
    print("="*55)

    # ── Step 1: Load papers from DB ──────────────────────────
    print("\n[1/4] Loading papers from database...")
    with engine.connect() as conn:
        # Load most recent MAX_PAPERS papers
        rows = conn.execute(text(f"""
            SELECT id, title, abstract, primary_category, published_date
            FROM papers
            WHERE abstract IS NOT NULL AND title IS NOT NULL
            ORDER BY published_date DESC NULLS LAST
            LIMIT {MAX_PAPERS}
        """)).fetchall()

    print(f"      Loaded {len(rows):,} papers for indexing")

    ids        = [r[0] for r in rows]
    titles     = [r[1] for r in rows]
    abstracts  = [r[2] for r in rows]
    categories = [r[3] for r in rows]

    # Text for indexing = title + abstract combined
    documents  = [f"{t}. {a}" for t, a in zip(titles, abstracts)]

    # ── Step 2: Build BM25 index ─────────────────────────────
    print("\n[2/4] Building BM25 keyword index...")
    from rank_bm25 import BM25Okapi

    tokenized = [doc.lower().split() for doc in tqdm(documents, desc="Tokenizing")]
    bm25 = BM25Okapi(tokenized)

    os.makedirs("data", exist_ok=True)
    with open(BM25_PATH, "wb") as f:
        pickle.dump(bm25, f)
    with open(IDS_PATH, "wb") as f:
        pickle.dump(ids, f)

    print(f"      BM25 index saved → {BM25_PATH}")

    # ── Step 3: Build ChromaDB semantic index ─────────────────
    print("\n[3/4] Building semantic index with ChromaDB...")
    print("      This is the slow part — ~30-60 min on CPU for 200K papers")
    print("      Go get chai ☕\n")

    import chromadb
    from chromadb.utils import embedding_functions

    client = chromadb.PersistentClient(path=CHROMA_PATH)

    # Delete existing collection if rebuilding
    try:
        client.delete_collection("papers")
        print("      Deleted existing collection")
    except:
        pass

    # Use sentence-transformers embedding function built into ChromaDB
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    collection = client.create_collection(
        name="papers",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )

    # Add in batches of EMBED_BATCH
    total = len(ids)
    added = 0

    with tqdm(total=total, desc="Embedding & indexing", unit="papers") as pbar:
        for start in range(0, total, EMBED_BATCH):
            end = min(start + EMBED_BATCH, total)

            batch_ids  = ids[start:end]
            batch_docs = documents[start:end]
            batch_meta = [
                {
                    "title":    titles[i][:200],
                    "category": categories[i] or "",
                }
                for i in range(start, end)
            ]

            try:
                collection.add(
                    ids=batch_ids,
                    documents=batch_docs,
                    metadatas=batch_meta
                )
                added += len(batch_ids)
            except Exception as e:
                print(f"\n      Warning: batch {start}-{end} failed: {e}")
                continue

            pbar.update(end - start)

    print(f"\n      Semantic index built — {added:,} papers indexed")
    print(f"      ChromaDB saved → {CHROMA_PATH}")

    # ── Step 4: Verify ────────────────────────────────────────
    print("\n[4/4] Verifying indexes...")

    # Test BM25
    with open(BM25_PATH, "rb") as f:
        bm25_test = pickle.load(f)
    scores = bm25_test.get_scores("transformer attention".split())
    top_idx = int(np.argsort(scores)[-1])
    print(f"      BM25 test query 'transformer attention'")
    print(f"      Top result: {titles[top_idx][:70]}...")

    # Test ChromaDB
    results = collection.query(
        query_texts=["transformer attention mechanism"],
        n_results=1
    )
    if results['ids'][0]:
        top_id = results['ids'][0][0]
        top_title = results['metadatas'][0][0]['title']
        print(f"      Semantic test query 'transformer attention mechanism'")
        print(f"      Top result: {top_title[:70]}...")

    print("\n" + "="*55)
    print("  All indexes built successfully!")
    print("  Ready to build the search API.")
    print("="*55 + "\n")

if __name__ == "__main__":
    build_indexes()