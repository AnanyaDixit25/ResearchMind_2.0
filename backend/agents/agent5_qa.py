"""
Agent 5 — Q&A Agent
Hybrid pipeline: semantic retrieval + extractive QA + generative answer.
All local, no API needed.
"""

import sys
sys.path.insert(0, ".")

import asyncio
import httpx
import re
from bs4 import BeautifulSoup
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
from typing import List

# ── Load models once at startup ───────────────────────────────────────────────
print("Loading Q&A models...")

# Already loaded in agent1 but we load separately here for isolation
retriever = SentenceTransformer("all-MiniLM-L6-v2")

# Extractive QA — finds exact answer span from passage
extractor = pipeline(
    "question-answering",
    model="deepset/roberta-base-squad2",
    device=-1  # CPU
)

# Generative — synthesizes natural language answer
generator = pipeline(
    "text2text-generation",
    model="google/flan-t5-base",
    device=-1  # CPU
)

print("Q&A models loaded.")


# ── Paper text cache (avoid re-fetching ar5iv) ────────────────────────────────
_paper_cache = {}


async def fetch_paper_sections(arxiv_id: str) -> List[dict]:
    """
    Fetch paper from ar5iv and split into labeled sections.
    Returns list of {section, text} dicts.
    """
    if arxiv_id in _paper_cache:
        return _paper_cache[arxiv_id]

    url = f"https://ar5iv.labs.arxiv.org/html/{arxiv_id}"

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(url)

        if response.status_code != 200:
            return []

        soup = BeautifulSoup(response.text, 'lxml')

        # Remove junk
        for tag in soup.find_all(['script', 'style', 'figure', 'table', 'math', 'header', 'footer', 'nav']):
            tag.decompose()
        for tag in soup.find_all(class_=re.compile(r'(footer|header|nav|ltx_page_footer|ltx_page_header)', re.I)):
            tag.decompose()

        sections = []
        current_section = "Abstract"
        current_paragraphs = []

        # Walk through all elements
        for elem in soup.find_all(['h1', 'h2', 'h3', 'h4', 'p']):
            if elem.name in ['h1', 'h2', 'h3', 'h4']:
                # Save previous section
                if current_paragraphs:
                    text = ' '.join(current_paragraphs).strip()
                    if len(text) > 100:
                        sections.append({
                            "section": current_section,
                            "text": text[:3000]
                        })
                current_section = elem.get_text().strip()[:80]
                current_paragraphs = []
            elif elem.name == 'p':
                t = elem.get_text(separator=' ').strip()
                t = re.sub(r'\s+', ' ', t)
                if len(t) > 50:
                    current_paragraphs.append(t)

        # Save last section
        if current_paragraphs:
            text = ' '.join(current_paragraphs).strip()
            if len(text) > 100:
                sections.append({
                    "section": current_section,
                    "text": text[:3000]
                })

        # Also split long sections into chunks of ~300 words for better retrieval
        chunked = []
        for sec in sections:
            words = sec["text"].split()
            if len(words) <= 300:
                chunked.append(sec)
            else:
                for i in range(0, len(words), 250):
                    chunk = ' '.join(words[i:i+300])
                    if len(chunk) > 100:
                        chunked.append({
                            "section": sec["section"],
                            "text": chunk
                        })

        _paper_cache[arxiv_id] = chunked
        print(f"[Agent 5] Fetched {len(chunked)} chunks for {arxiv_id}")
        return chunked

    except Exception as e:
        print(f"[Agent 5] Fetch error: {e}")
        return []


def retrieve_relevant_chunks(question: str, chunks: List[dict], top_k: int = 3) -> List[dict]:
    """
    Use MiniLM to find top-k most relevant chunks for the question.
    """
    if not chunks:
        return []

    question_emb = retriever.encode(question, convert_to_tensor=True)
    chunk_texts = [c["text"] for c in chunks]
    chunk_embs = retriever.encode(chunk_texts, convert_to_tensor=True)

    scores = util.cos_sim(question_emb, chunk_embs)[0]
    top_indices = scores.argsort(descending=True)[:top_k]

    results = []
    for idx in top_indices:
        idx = int(idx)
        results.append({
            "section": chunks[idx]["section"],
            "text": chunks[idx]["text"],
            "score": float(scores[idx])
        })

    return results


def extract_answer(question: str, passage: str) -> dict:
    """
    Use RoBERTa SQuAD2 to extract exact answer span from passage.
    """
    try:
        result = extractor(
            question=question,
            context=passage[:1500],  # RoBERTa has token limit
            max_answer_len=150
        )
        return {
            "answer": result["answer"],
            "confidence": round(result["score"], 3)
        }
    except Exception as e:
        return {"answer": "", "confidence": 0.0}


def generate_answer(question: str, passage: str, extracted: str) -> str:
    """
    Use Flan-T5 to generate a clean natural language answer.
    """
    # Build prompt
    prompt = f"""Answer the question based on the paper excerpt below.

Question: {question}

Paper excerpt: {passage[:800]}

Extracted answer hint: {extracted}

Answer in 1-2 clear sentences:"""

    try:
        result = generator(
            prompt,
            max_new_tokens=120,
            min_new_tokens=20,
            do_sample=False,
            num_beams=4
        )
        answer = result[0]["generated_text"].strip()
        # Clean up any prompt leakage
        if "Answer in" in answer:
            answer = answer.split("Answer in")[-1].strip()
        return answer
    except Exception as e:
        return extracted  # fallback to extractive answer


# ── Predefined smart questions ─────────────────────────────────────────────────
SUGGESTED_QUESTIONS = [
    "What is the main contribution of this paper?",
    "What dataset was used for experiments?",
    "What baseline models were compared against?",
    "What evaluation metrics were used?",
    "What are the limitations of this approach?",
    "What future work do the authors suggest?",
    "How does the proposed method work?",
    "What problem does this paper solve?",
    "What were the key results and findings?",
    "What architecture or model was proposed?",
]


# ── Main Agent 5 function ─────────────────────────────────────────────────────
async def run_qa_agent(
    arxiv_id: str,
    question: str,
    abstract: str = ""
) -> dict:
    """
    Full Q&A pipeline for a paper.
    Returns generated answer + source passage + section.
    """
    print(f"[Agent 5] Q: {question[:60]} | Paper: {arxiv_id}")

    # Step 1: Fetch paper sections
    chunks = await fetch_paper_sections(arxiv_id)

    # Fallback: if ar5iv not available, use abstract
    if not chunks and abstract:
        chunks = [{"section": "Abstract", "text": abstract}]

    if not chunks:
        return {
            "question": question,
            "answer": "Could not retrieve paper text. The paper may not be available on ar5iv yet.",
            "source_passage": "",
            "source_section": "",
            "confidence": 0.0,
            "method": "unavailable"
        }

    # Step 2: Retrieve relevant chunks
    relevant = retrieve_relevant_chunks(question, chunks, top_k=3)

    if not relevant:
        return {
            "question": question,
            "answer": "Could not find relevant sections for this question.",
            "source_passage": "",
            "source_section": "",
            "confidence": 0.0,
            "method": "unavailable"
        }

    best_chunk = relevant[0]
    best_passage = best_chunk["text"]
    best_section = best_chunk["section"]

    # Step 3: Extractive QA
    extracted = extract_answer(question, best_passage)
    extracted_text = extracted["answer"]
    confidence = extracted["confidence"]

    # Step 4: Generative answer
    if extracted_text and confidence > 0.1:
        final_answer = generate_answer(question, best_passage, extracted_text)
    else:
        # Low confidence — just use generative directly on passage
        final_answer = generate_answer(question, best_passage, "")

    print(f"[Agent 5] Answer generated (confidence: {confidence})")

    return {
        "question": question,
        "answer": final_answer,
        "extracted_span": extracted_text,
        "source_passage": best_passage[:400] + "..." if len(best_passage) > 400 else best_passage,
        "source_section": best_section,
        "confidence": confidence,
        "relevant_chunks": [
            {"section": r["section"], "score": round(r["score"], 3)}
            for r in relevant
        ],
        "method": "hybrid",
        "suggested_questions": SUGGESTED_QUESTIONS
    }