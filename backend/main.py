"""
ResearchMind — FastAPI Backend
Run with: uvicorn backend.main:app --port 8000
"""

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from backend.agents.agent1_search import search_papers, get_paper_by_id, get_categories
from backend.agents.agent2_literature import run_literature_agent
from backend.agents.agent3_hypothesis import run_hypothesis_agent
from backend.agents.agent4_pipeline import run_pipeline_agent
from backend.agents.agent5_qa import run_qa_agent, SUGGESTED_QUESTIONS

app = FastAPI(title="ResearchMind API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"status": "ResearchMind API is running"}

@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1),
    top_k: int = Query(default=20, le=50),
    category: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    mode: str = Query(default="hybrid", pattern="^(hybrid|semantic|keyword)$")
):
    results = search_papers(
        query=q,
        top_k=top_k,
        category_filter=category,
        year_from=year_from,
        year_to=year_to,
        search_mode=mode
    )
    return {
        "query": q,
        "total": len(results),
        "results": results
    }

@app.get("/api/paper/{paper_id:path}/literature")
async def literature_agent(paper_id: str):
    paper = get_paper_by_id(paper_id)
    abstract = paper.get("abstract", "") if paper else ""
    result = await run_literature_agent(paper_id, abstract)
    return result

@app.get("/api/paper/{paper_id:path}/hypothesis")
async def hypothesis_agent(paper_id: str):
    paper = get_paper_by_id(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    result = await run_hypothesis_agent(
        arxiv_id=paper_id,
        title=paper.get("title", ""),
        abstract=paper.get("abstract", "")
    )
    return result

@app.get("/api/paper/{paper_id:path}/pipeline")
async def pipeline_agent(paper_id: str):
    paper = get_paper_by_id(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    result = await run_pipeline_agent(
        arxiv_id=paper_id,
        title=paper.get("title", ""),
        abstract=paper.get("abstract", ""),
        category=paper.get("primary_category", "")
    )
    return result

@app.get("/api/paper/{paper_id:path}/qa")
async def qa_agent(paper_id: str, q: str = Query(..., min_length=3)):
    paper = get_paper_by_id(paper_id)
    abstract = paper.get("abstract", "") if paper else ""
    result = await run_qa_agent(
        arxiv_id=paper_id,
        question=q,
        abstract=abstract
    )
    return result


@app.get("/api/paper/{paper_id:path}/qa/suggestions")
async def qa_suggestions(paper_id: str):
    return {"suggestions": SUGGESTED_QUESTIONS}


@app.get("/api/paper/{paper_id:path}")
def get_paper(paper_id: str):
    paper = get_paper_by_id(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper

@app.get("/api/categories")
def categories():
    return {"categories": get_categories()}