"""
Ingestion script — reads filtered_ai_ml_papers.csv and loads into PostgreSQL.
Run once: python -m backend.ingestion.load_kaggle
"""

import sys
import os
sys.path.insert(0, ".")

import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import text
from tqdm import tqdm
import ast
from datetime import date

from backend.db.connection import engine, SessionLocal
from backend.db.models import Paper

# ── Config ──────────────────────────────────────────────────────────────────
CSV_PATH = "data/filtered_ai_ml_papers.csv"
BATCH_SIZE = 500  # insert 500 rows at a time — safe for 16GB RAM

def parse_arxiv_date(arxiv_id: str):
    """
    Extract date from ArXiv ID.
    Old format: 704.0047 → 2007-04-01
    New format: 2301.00001 → 2023-01-01
    """
    try:
        arxiv_id = str(arxiv_id).strip()
        if '.' in arxiv_id:
            prefix = arxiv_id.split('.')[0]
            # New format: 2301, 1706, etc.
            if len(prefix) == 4:
                year = int(prefix[:2])
                month = int(prefix[2:])
                year = 2000 + year if year < 50 else 1900 + year
                month = max(1, min(12, month))
                return date(year, month, 1)
            # Old format: 704, 9801, etc.
            elif len(prefix) <= 3:
                year = 2000 + int(prefix[:2]) if len(prefix) >= 2 else 2000
                return date(year, 1, 1)
    except:
        pass
    return None

def parse_authors(authors_str: str) -> str:
    """Clean up author string for storage."""
    try:
        if pd.isna(authors_str):
            return ""
        return str(authors_str)[:500]  # cap at 500 chars
    except:
        return ""

def get_primary_category(categories_str: str) -> str:
    """Get first category from space-separated list."""
    try:
        if pd.isna(categories_str):
            return ""
        return str(categories_str).split()[0]
    except:
        return ""

def load_data():
    print(f"\nReading CSV file...")
    
    # Read in chunks to avoid loading 700K rows at once into RAM
    chunk_size = 5000
    
    # First get total row count for progress bar
    print("Counting rows (this takes ~30 seconds)...")
    total = sum(1 for _ in open(CSV_PATH, encoding='utf-8')) - 1
    print(f"Total papers to load: {total:,}")
    
    # Check how many already loaded
    with engine.connect() as conn:
        existing = conn.execute(text("SELECT COUNT(*) FROM papers")).scalar()
    
    if existing > 0:
        print(f"\n{existing:,} papers already in database.")
        answer = input("Do you want to reload from scratch? (yes/no): ").strip().lower()
        if answer == 'yes':
            with engine.connect() as conn:
                conn.execute(text("DELETE FROM papers"))
                conn.commit()
            print("Cleared existing papers.")
        else:
            print("Skipping load. Using existing data.")
            return

    print(f"\nLoading papers into PostgreSQL...")
    print(f"Batch size: {BATCH_SIZE} | Chunk size: {chunk_size}")
    print("This will take 5-15 minutes for 700K papers...\n")

    db: Session = SessionLocal()
    loaded = 0
    skipped = 0
    batch = []

    try:
        # Read CSV in chunks
        reader = pd.read_csv(
            CSV_PATH,
            chunksize=chunk_size,
            encoding='utf-8',
            on_bad_lines='skip',  # skip malformed rows
            low_memory=False
        )

        with tqdm(total=total, desc="Loading papers", unit="papers") as pbar:
            for chunk in reader:
                for _, row in chunk.iterrows():
                    try:
                        # Skip rows with no title or abstract
                        if pd.isna(row.get('title')) or pd.isna(row.get('abstract')):
                            skipped += 1
                            pbar.update(1)
                            continue

                        paper = Paper(
                            id=str(row['id']).strip(),
                            title=str(row['title']).strip()[:500],
                            abstract=str(row['abstract']).strip()[:3000],
                            authors=parse_authors(row.get('authors', '')),
                            categories=str(row.get('categories', '')),
                            primary_category=get_primary_category(row.get('categories', '')),
                            published_date=parse_arxiv_date(row['id']),
                            updated_date=None,
                            doi=str(row.get('doi', ''))[:200] if not pd.isna(row.get('doi', float('nan'))) else None,
                            journal_ref=str(row.get('journal-ref', ''))[:300] if not pd.isna(row.get('journal-ref', float('nan'))) else None,
                            submitter=str(row.get('submitter', ''))[:200] if not pd.isna(row.get('submitter', float('nan'))) else None,
                        )
                        batch.append(paper)
                        loaded += 1

                        # Insert batch when it reaches BATCH_SIZE
                        if len(batch) >= BATCH_SIZE:
                            db.bulk_save_objects(batch)
                            db.commit()
                            batch = []

                        pbar.update(1)

                    except Exception as e:
                        skipped += 1
                        pbar.update(1)
                        continue

                # Insert any remaining in batch after each chunk
                if batch:
                    db.bulk_save_objects(batch)
                    db.commit()
                    batch = []

        # Final batch
        if batch:
            db.bulk_save_objects(batch)
            db.commit()

    except Exception as e:
        print(f"\nError during load: {e}")
        db.rollback()
        raise
    finally:
        db.close()

    print(f"\n{'='*50}")
    print(f"✓ Successfully loaded: {loaded:,} papers")
    print(f"✗ Skipped (bad rows):  {skipped:,} papers")
    print(f"{'='*50}")

    # Verify
    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM papers")).scalar()
        cats = conn.execute(text("""
            SELECT primary_category, COUNT(*) as cnt 
            FROM papers 
            GROUP BY primary_category 
            ORDER BY cnt DESC 
            LIMIT 10
        """)).fetchall()
    
    print(f"\nDatabase now has {count:,} papers")
    print("\nTop 10 categories:")
    for cat, cnt in cats:
        print(f"  {cat:<15} {cnt:>8,} papers")

if __name__ == "__main__":
    load_data()