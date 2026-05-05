from sqlalchemy import Column, Text, Date, Boolean, Integer, DateTime
from sqlalchemy.sql import func
from backend.db.connection import Base

class Paper(Base):
    __tablename__ = "papers"

    id               = Column(Text, primary_key=True)
    title            = Column(Text, nullable=False)
    abstract         = Column(Text)
    authors          = Column(Text)
    categories       = Column(Text)
    primary_category = Column(Text)
    published_date   = Column(Date)
    updated_date     = Column(Date)
    doi              = Column(Text)
    journal_ref      = Column(Text)
    submitter        = Column(Text)
    has_fulltext     = Column(Boolean, default=False)
    fulltext_cache   = Column(Text)

class PaperMetadata(Base):
    __tablename__ = "paper_metadata"

    paper_id          = Column(Text, primary_key=True)
    citation_count    = Column(Integer, default=0)
    reference_count   = Column(Integer, default=0)
    tldr              = Column(Text)
    open_access_url   = Column(Text)
    pwc_task          = Column(Text)
    pwc_methods       = Column(Text)
    pwc_datasets      = Column(Text)
    sota_results      = Column(Text)
    fetched_at        = Column(DateTime, server_default=func.now())