import sys
sys.path.insert(0, ".")

from sqlalchemy import text
from backend.db.connection import engine, Base
from backend.db import models

def setup():
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)

    with engine.connect() as conn:
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_papers_category 
            ON papers(primary_category)
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_papers_date 
            ON papers(published_date DESC)
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_title_fts 
            ON papers USING gin(to_tsvector('english', title))
        """))
        conn.commit()

    print("Done. All tables and indexes created.")

if __name__ == "__main__":
    setup()