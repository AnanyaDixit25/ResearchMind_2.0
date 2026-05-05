"""
Agent 1 — Search & Discovery
Hybrid BM25 + Semantic search over 200K indexed papers.
"""

import sys
sys.path.insert(0, ".")

import pickle
import numpy as np
from typing import List, Optional
from sqlalchemy import text
from backend.db.connection import engine

# ── Paths ────────────────────────────────────────────────────────────────────
BM25_PATH = "data/bm25_index.pkl"
IDS_PATH  = "data/paper_ids.pkl"
CHROMA_PATH = "data/chroma_db"

# ── Load indexes once at startup ─────────────────────────────────────────────
print("Loading search indexes...")

with open(BM25_PATH, "rb") as f:
    bm25 = pickle.load(f)

with open(IDS_PATH, "rb") as f:
    indexed_ids = pickle.load(f)

import chromadb
from chromadb.utils import embedding_functions

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
collection = chroma_client.get_collection(name="papers", embedding_function=ef)

print(f"Search indexes loaded — {len(indexed_ids):,} papers indexed")


# ── Core search function ──────────────────────────────────────────────────────
def search_papers(
    query: str,
    top_k: int = 20,
    category_filter: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    search_mode: str = "hybrid"  # "hybrid", "semantic", "keyword"
) -> List[dict]:
    """
    Main search function.
    Returns list of paper dicts ranked by relevance.
    """

    if not query or not query.strip():
        return []

    query = query.strip()

    # ── BM25 keyword search ───────────────────────────────────────────────
    bm25_ids = set()
    bm25_scores = {}

    if search_mode in ("hybrid", "keyword"):
        tokens = query.lower().split()
        scores = bm25.get_scores(tokens)
        top_n = 100
        top_indices = np.argsort(scores)[-top_n:][::-1]

        for idx in top_indices:
            if scores[idx] > 0:
                pid = indexed_ids[idx]
                bm25_ids.add(pid)
                bm25_scores[pid] = float(scores[idx])

    # ── Semantic search ───────────────────────────────────────────────────
    semantic_ids = set()
    semantic_scores = {}

    if search_mode in ("hybrid", "semantic"):
        results = collection.query(
            query_texts=[query],
            n_results=100
        )
        for pid, distance in zip(
            results['ids'][0],
            results['distances'][0]
        ):
            semantic_ids.add(pid)
            # Convert cosine distance to similarity score
            semantic_scores[pid] = float(1 - distance)

    # ── Combine scores (hybrid fusion) ───────────────────────────────────
    if search_mode == "hybrid":
        all_ids = bm25_ids | semantic_ids

        # Normalize BM25 scores to 0-1
        if bm25_scores:
            max_bm25 = max(bm25_scores.values())
            if max_bm25 > 0:
                bm25_scores = {k: v/max_bm25 for k, v in bm25_scores.items()}

        combined = {}
        for pid in all_ids:
            b_score = bm25_scores.get(pid, 0)
            s_score = semantic_scores.get(pid, 0)
            # 40% BM25 + 60% semantic
            combined[pid] = 0.4 * b_score + 0.6 * s_score

        candidate_ids = sorted(combined.keys(), key=lambda x: combined[x], reverse=True)[:50]

    elif search_mode == "keyword":
        candidate_ids = sorted(bm25_ids, key=lambda x: bm25_scores[x], reverse=True)[:50]

    else:  # semantic only
        candidate_ids = sorted(semantic_ids, key=lambda x: semantic_scores[x], reverse=True)[:50]

    if not candidate_ids:
        return []

    # ── Fetch full paper details from PostgreSQL ──────────────────────────
    placeholders = ",".join([f"'{pid}'" for pid in candidate_ids])

    filters = []
    if category_filter:
        filters.append(f"AND primary_category = '{category_filter}'")
    if year_from:
        filters.append(f"AND EXTRACT(YEAR FROM published_date) >= {year_from}")
    if year_to:
        filters.append(f"AND EXTRACT(YEAR FROM published_date) <= {year_to}")

    filter_sql = " ".join(filters)

    query_sql = f"""
        SELECT 
            id, title, abstract, authors,
            categories, primary_category,
            published_date, doi, journal_ref
        FROM papers
        WHERE id IN ({placeholders})
        {filter_sql}
    """

    with engine.connect() as conn:
        rows = conn.execute(text(query_sql)).fetchall()

    if not rows:
        return []

    # ── Build result list with scores ─────────────────────────────────────
    score_map = {}
    if search_mode == "hybrid":
        score_map = combined
    elif search_mode == "keyword":
        score_map = bm25_scores
    else:
        score_map = semantic_scores

    papers = []
    for row in rows:
        pid = row[0]
        score = score_map.get(pid, 0)
        papers.append({
            "id": pid,
            "title": row[1],
            "abstract": row[2][:400] + "..." if row[2] and len(row[2]) > 400 else row[2],
            "abstract_full": row[2],
            "authors": row[3],
            "categories": row[4],
            "primary_category": row[5],
            "published_date": str(row[6]) if row[6] else None,
            "doi": row[7],
            "journal_ref": row[8],
            "score": round(score, 4),
            "arxiv_url": f"https://arxiv.org/abs/{pid}",
            "pdf_url": f"https://arxiv.org/pdf/{pid}",
            "ar5iv_url": f"https://ar5iv.labs.arxiv.org/html/{pid}"
        })

    # Sort by score
    papers.sort(key=lambda x: x["score"], reverse=True)
    return papers[:top_k]


def get_paper_by_id(paper_id: str) -> Optional[dict]:
    """Fetch a single paper by its ArXiv ID."""
    with engine.connect() as conn:
        row = conn.execute(text(f"""
            SELECT id, title, abstract, authors,
                   categories, primary_category,
                   published_date, doi, journal_ref
            FROM papers WHERE id = '{paper_id}'
        """)).fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "title": row[1],
        "abstract": row[2],
        "authors": row[3],
        "categories": row[4],
        "primary_category": row[5],
        "published_date": str(row[6]) if row[6] else None,
        "doi": row[7],
        "journal_ref": row[8],
        "arxiv_url": f"https://arxiv.org/abs/{row[0]}",
        "pdf_url": f"https://arxiv.org/pdf/{row[0]}",
        "ar5iv_url": f"https://ar5iv.labs.arxiv.org/html/{row[0]}"
    }


def get_categories() -> List[str]:
    """Get all unique categories from the database."""
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT primary_category, COUNT(*) as cnt
            FROM papers
            WHERE primary_category IS NOT NULL
            GROUP BY primary_category
            ORDER BY cnt DESC
        """)).fetchall()
    return [row[0] for row in rows if row[0]]