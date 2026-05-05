"""
Agent 2 — Literature Agent
Fetches full paper text from ar5iv, summarizes with BART,
fetches related papers and TLDR from Semantic Scholar.
"""

import sys
sys.path.insert(0, ".")

import httpx
import asyncio
from bs4 import BeautifulSoup
from typing import Optional
import re

# ── Summarization model (loaded once) ────────────────────────────────────────
print("Loading BART summarization model...")
from transformers import pipeline

summarizer = pipeline(
    "summarization",
    model="facebook/bart-large-cnn",
    device=-1  # CPU
)
print("BART model loaded.")


# ── ar5iv full text fetcher ───────────────────────────────────────────────────
async def fetch_ar5iv_text(arxiv_id: str) -> dict:
    url = f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(url)

        if response.status_code != 200:
            return {"error": f"ar5iv returned {response.status_code}", "full_available": False}

        soup = BeautifulSoup(response.text, 'lxml')

        for tag in soup.find_all(['script', 'style', 'figure', 'table', 'math']):
            tag.decompose()

        # Remove header, footer, nav junk
        for tag in soup.find_all(['header', 'footer', 'nav']):
            tag.decompose()

# Remove arXiv Labs footer specifically
        for tag in soup.find_all(class_=re.compile(r'(footer|header|nav|sidebar|ltx_page_footer|ltx_page_header)', re.I)):
            tag.decompose()

        for tag in soup.find_all(id=re.compile(r'(footer|header|nav|sidebar)', re.I)):
            tag.decompose()

        sections = {
            "introduction": "",
            "related_work": "",
            "conclusion": "",
            "methodology": "",
            "full_available": True,
            "url": url
        }

        # Strategy 1: look for section divs with class names
        section_map = {
            "introduction": ["introduction", "background"],
            "related_work": ["related", "prior", "literature"],
            "conclusion": ["conclusion", "summary", "discussion"],
            "methodology": ["method", "approach", "model", "framework", "architecture", "proposed"]
        }

        # Try finding all elements that look like headings
        all_headings = soup.find_all(['h1','h2','h3','h4','h5',
                                       'div', 'span'],
                                      class_=re.compile(r'(head|title|section)', re.I))

        # Also get plain h tags
        all_headings += soup.find_all(['h1','h2','h3','h4'])

        seen = set()
        for heading in all_headings:
            heading_text = heading.get_text().lower().strip()
            if not heading_text or len(heading_text) > 100:
                continue
            if heading_text in seen:
                continue
            seen.add(heading_text)

            section_type = None
            for stype, keywords in section_map.items():
                if any(kw in heading_text for kw in keywords):
                    section_type = stype
                    break

            if not section_type:
                continue

            if sections[section_type]:
                continue

            # Collect text after this heading
            text_parts = []
            total_chars = 0

            # Try siblings first
            for sibling in heading.find_next_siblings():
                if sibling.name in ['h1','h2','h3','h4']:
                    break
                if total_chars >= 2000:
                    break
                t = sibling.get_text(separator=' ').strip()
                t = re.sub(r'\s+', ' ', t)
                if t and len(t) > 30:
                    text_parts.append(t)
                    total_chars += len(t)

            # If no siblings, try parent's next sibling
            if not text_parts:
                parent = heading.parent
                if parent:
                    for sibling in parent.find_next_siblings():
                        if sibling.name in ['h1','h2','h3','h4','section']:
                            break
                        if total_chars >= 2000:
                            break
                        t = sibling.get_text(separator=' ').strip()
                        t = re.sub(r'\s+', ' ', t)
                        if t and len(t) > 30:
                            text_parts.append(t)
                            total_chars += len(t)

            if text_parts:
                sections[section_type] = ' '.join(text_parts)[:2000]

        # Strategy 2: if still empty, try finding by section id or class
        if not any([sections["introduction"], sections["related_work"],
                    sections["conclusion"], sections["methodology"]]):

            for section in soup.find_all(['section', 'div'],
                                          id=re.compile(r'(intro|related|conclu|method)', re.I)):
                text = section.get_text(separator=' ').strip()
                text = re.sub(r'\s+', ' ', text)[:2000]
                sid = (section.get('id') or '').lower()

                if 'intro' in sid and not sections['introduction']:
                    sections['introduction'] = text
                elif 'related' in sid and not sections['related_work']:
                    sections['related_work'] = text
                elif 'conclu' in sid and not sections['conclusion']:
                    sections['conclusion'] = text
                elif 'method' in sid and not sections['methodology']:
                    sections['methodology'] = text

        # Strategy 3: fallback — grab first 4 large paragraphs as introduction
        if not sections['introduction']:
            all_paras = soup.find_all('p')
            large_paras = [p.get_text(separator=' ').strip()
                          for p in all_paras
                          if len(p.get_text()) > 100][:6]
            if large_paras:
                sections['introduction'] = ' '.join(large_paras)[:2000]
                sections['full_available'] = True

        return sections

    except httpx.TimeoutException:
        return {"error": "Request timed out", "full_available": False}
    except Exception as e:
        return {"error": str(e), "full_available": False}
# ── BART summarizer ───────────────────────────────────────────────────────────
def summarize_text(text: str, max_length: int = 150, min_length: int = 50) -> str:
    """Summarize text using BART. Returns original if too short."""
    if not text or len(text.split()) < 50:
        return text

    # BART has 1024 token limit — truncate input
    words = text.split()
    if len(words) > 600:
        text = ' '.join(words[:600])

    try:
        result = summarizer(
            text,
            max_length=max_length,
            min_length=min_length,
            do_sample=False,
            truncation=True
        )
        return result[0]['summary_text']
    except Exception as e:
        # If summarization fails, return first 300 words
        return ' '.join(text.split()[:300]) + "..."


# ── Semantic Scholar API ──────────────────────────────────────────────────────
async def fetch_semantic_scholar(arxiv_id: str) -> dict:
    """
    Fetch paper metadata from Semantic Scholar:
    - TLDR (pre-computed summary)
    - Citation count
    - Related/recommended papers
    """
    base_url = "https://api.semanticscholar.org/graph/v1"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:

            # Get paper details with TLDR
            paper_url = f"{base_url}/paper/arXiv:{arxiv_id}"
            params = {
                "fields": "title,abstract,tldr,citationCount,referenceCount,year,authors,openAccessPdf,influentialCitationCount"
            }
            resp = await client.get(paper_url, params=params)

            paper_data = {}
            if resp.status_code == 200:
                data = resp.json()
                paper_data = {
                    "tldr": data.get("tldr", {}).get("text", "") if data.get("tldr") else "",
                    "citation_count": data.get("citationCount", 0),
                    "reference_count": data.get("referenceCount", 0),
                    "influential_citations": data.get("influentialCitationCount", 0),
                    "open_access_pdf": data.get("openAccessPdf", {}).get("url", "") if data.get("openAccessPdf") else "",
                    "ss_paper_id": data.get("paperId", "")
                }

            # Get recommended papers
            related = []
            if paper_data.get("ss_paper_id"):
                rec_url = f"https://api.semanticscholar.org/recommendations/v1/papers/forpaper/{paper_data['ss_paper_id']}"
                rec_params = {"fields": "title,authors,year,citationCount,externalIds", "limit": 6}
                rec_resp = await client.get(rec_url, params=rec_params)

                if rec_resp.status_code == 200:
                    rec_data = rec_resp.json()
                    for p in rec_data.get("recommendedPapers", [])[:6]:
                        authors = p.get("authors", [])
                        arxiv_ext = p.get("externalIds", {}).get("ArXiv", "")
                        related.append({
                            "title": p.get("title", ""),
                            "authors": ", ".join([a.get("name", "") for a in authors[:3]]),
                            "year": p.get("year", ""),
                            "citations": p.get("citationCount", 0),
                            "arxiv_id": arxiv_ext,
                            "arxiv_url": f"https://arxiv.org/abs/{arxiv_ext}" if arxiv_ext else ""
                        })

            paper_data["related_papers"] = related
            return paper_data

    except Exception as e:
        return {"error": str(e), "related_papers": []}


# ── Main Agent 2 function ─────────────────────────────────────────────────────
async def run_literature_agent(arxiv_id: str, abstract: str = "") -> dict:
    """
    Full Literature Agent pipeline.
    Returns structured analysis of the paper.
    """

    print(f"[Agent 2] Running for paper: {arxiv_id}")

    # Run ar5iv fetch and Semantic Scholar in parallel
    ar5iv_task = fetch_ar5iv_text(arxiv_id)
    ss_task = fetch_semantic_scholar(arxiv_id)

    ar5iv_data, ss_data = await asyncio.gather(ar5iv_task, ss_task)

    # Summarize sections
    summaries = {}

    if ar5iv_data.get("full_available", False):
        print(f"[Agent 2] Full text found — summarizing sections...")

        if ar5iv_data.get("introduction"):
            summaries["introduction"] = summarize_text(
                ar5iv_data["introduction"], max_length=120, min_length=40
            )

        if ar5iv_data.get("related_work"):
            summaries["related_work"] = summarize_text(
                ar5iv_data["related_work"], max_length=120, min_length=40
            )

        if ar5iv_data.get("conclusion"):
            summaries["conclusion"] = summarize_text(
                ar5iv_data["conclusion"], max_length=100, min_length=30
            )

        if ar5iv_data.get("methodology"):
            summaries["methodology"] = summarize_text(
                ar5iv_data["methodology"], max_length=120, min_length=40
            )
    else:
        # Fallback: summarize abstract if no full text
        print(f"[Agent 2] No full text — using abstract")
        if abstract:
            summaries["abstract_summary"] = summarize_text(
                abstract, max_length=100, min_length=30
            )

    result = {
        "arxiv_id": arxiv_id,
        "full_text_available": ar5iv_data.get("full_available", False),
        "ar5iv_url": ar5iv_data.get("url", f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"),
        "summaries": summaries,
        "tldr": ss_data.get("tldr", ""),
        "citation_count": ss_data.get("citation_count", 0),
        "reference_count": ss_data.get("reference_count", 0),
        "influential_citations": ss_data.get("influential_citations", 0),
        "open_access_pdf": ss_data.get("open_access_pdf", ""),
        "related_papers": ss_data.get("related_papers", []),
        "error": ar5iv_data.get("error", "") or ss_data.get("error", "")
    }

    print(f"[Agent 2] Done — {len(summaries)} sections summarized, {len(result['related_papers'])} related papers")
    return result