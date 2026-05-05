"""
Agent 3 — Hypothesis Agent
Extracts research gaps, proposes novel directions,
fetches SOTA benchmarks from PapersWithCode.
"""

import sys
sys.path.insert(0, ".")

import httpx
import asyncio
from keybert import KeyBERT
from typing import List
import re

# ── KeyBERT model (loaded once, reuses SBERT) ────────────────────────────────
print("Loading KeyBERT model...")
kw_model = KeyBERT(model="all-MiniLM-L6-v2")
print("KeyBERT loaded.")


# ── Gap analysis knowledge base ───────────────────────────────────────────────
# Maps research keywords to known open problems in that area
GAP_KNOWLEDGE_BASE = {
    "transformer": [
        "Quadratic attention complexity limits scalability to very long sequences",
        "Transformers require massive compute — efficient training on limited hardware remains unsolved",
        "Poor sample efficiency compared to human learning",
        "Interpretability of attention heads is still not well understood",
        "Catastrophic forgetting in continual learning settings",
    ],
    "attention": [
        "Linear attention approximations lose significant accuracy",
        "Cross-modal attention alignment between vision and language is inconsistent",
        "Attention mechanisms struggle with very long-range dependencies beyond 8K tokens",
        "Computational cost of multi-head attention at inference time",
    ],
    "graph neural network": [
        "Over-smoothing problem in deep GNNs limits expressiveness",
        "Scalability to billion-node graphs remains a challenge",
        "GNNs struggle with heterogeneous graph types",
        "Limited theoretical understanding of GNN generalization bounds",
        "Dynamic graphs where topology changes over time",
    ],
    "reinforcement learning": [
        "Sample inefficiency — requires millions of environment interactions",
        "Reward hacking and specification gaming in complex environments",
        "Poor generalization to out-of-distribution environments",
        "Sparse reward settings remain extremely challenging",
        "Safe exploration without catastrophic failures",
    ],
    "federated learning": [
        "Communication overhead between clients and server",
        "Non-IID data distribution across clients degrades performance",
        "Privacy guarantees under differential privacy reduce accuracy significantly",
        "Byzantine-robust aggregation against malicious clients",
        "Personalization vs. generalization trade-off",
    ],
    "diffusion": [
        "Slow sampling speed — many denoising steps required",
        "High memory consumption during training",
        "Limited controllability and fine-grained editing",
        "Semantic consistency across long video generation",
        "3D consistency in multi-view generation",
    ],
    "large language model": [
        "Hallucination — generating confident but factually wrong outputs",
        "Context window limitations for very long documents",
        "Alignment with human values remains imperfect",
        "Enormous inference cost makes deployment expensive",
        "Reasoning over structured data and tables",
    ],
    "object detection": [
        "Performance on small objects in dense scenes",
        "Domain gap between synthetic and real-world data",
        "Real-time detection on edge devices with limited compute",
        "Few-shot detection with minimal labeled examples",
        "3D object detection from single monocular cameras",
    ],
    "segmentation": [
        "Zero-shot segmentation of unseen object categories",
        "Video object segmentation with occlusion handling",
        "Medical image segmentation with limited annotations",
        "Real-time panoptic segmentation for autonomous driving",
    ],
    "generative": [
        "Training instability in adversarial setups",
        "Mode collapse — limited diversity in outputs",
        "Evaluation metrics don't correlate well with human perception",
        "Controllable generation without retraining",
        "Bias and fairness in generated content",
    ],
    "knowledge graph": [
        "Handling temporal dynamics in knowledge graphs",
        "Multi-hop reasoning over incomplete graphs",
        "Scalable embedding for billion-scale KGs",
        "Cross-lingual knowledge transfer",
    ],
    "contrastive learning": [
        "Dependence on large batch sizes for negative samples",
        "Collapse in self-supervised settings without careful design",
        "Limited performance on fine-grained discrimination tasks",
        "Understanding what representations are actually learned",
    ],
}

# Research direction templates
DIRECTION_TEMPLATES = [
    "Investigate {keyword} in low-resource settings with limited labeled data",
    "Develop more efficient {keyword} methods for edge deployment",
    "Explore cross-domain transfer of {keyword} representations",
    "Combine {keyword} with symbolic reasoning for better interpretability",
    "Apply {keyword} to multimodal settings beyond single-modality benchmarks",
    "Study theoretical guarantees and convergence properties of {keyword}",
    "Improve {keyword} robustness under distribution shift and adversarial attacks",
    "Scale {keyword} to real-world industrial datasets beyond academic benchmarks",
]


# ── PapersWithCode SOTA fetcher ───────────────────────────────────────────────
async def fetch_pwc_sota(keywords: List[str]) -> dict:
    """
    Fetch SOTA benchmark results from PapersWithCode
    for the most relevant task found from keywords.
    """
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:

            # Search for tasks matching our keywords
            for kw in keywords[:3]:
                search_url = f"https://paperswithcode.com/api/v1/tasks/"
                params = {"q": kw, "limit": 3}
                resp = await client.get(search_url, params=params)

                if resp.status_code == 200:
                    data = resp.json()
                    tasks = data.get("results", [])

                    if tasks:
                        task = tasks[0]
                        task_id = task.get("id", "")
                        task_name = task.get("name", "")

                        # Get SOTA results for this task
                        sota_url = f"https://paperswithcode.com/api/v1/tasks/{task_id}/results/"
                        sota_resp = await client.get(sota_url, params={"limit": 5})

                        results = []
                        if sota_resp.status_code == 200:
                            sota_data = sota_resp.json()
                            for r in sota_data.get("results", [])[:5]:
                                results.append({
                                    "model": r.get("method", {}).get("name", "") if r.get("method") else "",
                                    "paper": r.get("paper", {}).get("title", "") if r.get("paper") else "",
                                    "metrics": r.get("metrics", {}),
                                    "year": r.get("paper", {}).get("year", "") if r.get("paper") else "",
                                })

                        if results or task_name:
                            return {
                                "task_name": task_name,
                                "task_url": f"https://paperswithcode.com/task/{task_id}",
                                "sota_results": results
                            }

        return {"task_name": "", "sota_results": []}

    except Exception as e:
        return {"task_name": "", "sota_results": [], "error": str(e)}


# ── Keyword extraction ────────────────────────────────────────────────────────
def extract_keywords(text: str, top_n: int = 10) -> List[str]:
    """Extract keywords from abstract/title using KeyBERT."""
    if not text or len(text.split()) < 10:
        return []

    try:
        keywords = kw_model.extract_keywords(
            text,
            keyphrase_ngram_range=(1, 2),
            stop_words='english',
            use_maxsum=True,
            nr_candidates=20,
            top_n=top_n
        )
        return [kw[0] for kw in keywords]
    except Exception as e:
        return []


# ── Gap matcher ───────────────────────────────────────────────────────────────
def find_relevant_gaps(keywords: List[str], title: str, abstract: str) -> List[str]:
    """
    Match extracted keywords against gap knowledge base.
    Returns list of relevant research gaps.
    """
    combined_text = (title + " " + abstract).lower()
    found_gaps = []
    matched_topics = set()

    for topic, gaps in GAP_KNOWLEDGE_BASE.items():
        topic_words = topic.split()
        if any(word in combined_text for word in topic_words):
            if topic not in matched_topics:
                matched_topics.add(topic)
                found_gaps.extend(gaps[:3])  # take top 3 gaps per topic

    # Also match from extracted keywords
    for kw in keywords:
        kw_lower = kw.lower()
        for topic, gaps in GAP_KNOWLEDGE_BASE.items():
            if topic in kw_lower or kw_lower in topic:
                if topic not in matched_topics:
                    matched_topics.add(topic)
                    found_gaps.extend(gaps[:2])

    # Deduplicate while preserving order
    seen = set()
    unique_gaps = []
    for gap in found_gaps:
        if gap not in seen:
            seen.add(gap)
            unique_gaps.append(gap)

    return unique_gaps[:6]  # return top 6 gaps


def generate_directions(keywords: List[str]) -> List[str]:
    """Generate research directions from keywords."""
    if not keywords:
        return []

    directions = []
    top_kws = keywords[:4]

    for kw in top_kws:
        for template in DIRECTION_TEMPLATES[:3]:
            directions.append(template.format(keyword=kw))

    return directions[:8]


# ── Main Agent 3 function ─────────────────────────────────────────────────────
async def run_hypothesis_agent(
    arxiv_id: str,
    title: str,
    abstract: str,
    lit_summaries: dict = None
) -> dict:
    """
    Full Hypothesis Agent pipeline.
    Returns gaps, directions, SOTA benchmarks.
    """

    print(f"[Agent 3] Running for paper: {arxiv_id}")

    # Combine all available text
    full_text = title + " " + abstract
    if lit_summaries:
        for section_text in lit_summaries.values():
            full_text += " " + section_text

    # Step 1: Extract keywords
    keywords = extract_keywords(full_text, top_n=10)
    print(f"[Agent 3] Keywords: {keywords[:5]}")

    # Step 2: Find research gaps
    gaps = find_relevant_gaps(keywords, title, abstract)
    print(f"[Agent 3] Found {len(gaps)} gaps")

    # Step 3: Generate research directions
    directions = generate_directions(keywords)

    # Step 4: Fetch SOTA from PapersWithCode (parallel)
    pwc_data = await fetch_pwc_sota(keywords[:3])
    print(f"[Agent 3] PapersWithCode task: {pwc_data.get('task_name', 'none')}")

    # Step 5: Build interdisciplinary suggestion
    interdisciplinary = build_interdisciplinary(keywords, title)

    result = {
        "arxiv_id": arxiv_id,
        "keywords": keywords,
        "research_gaps": gaps,
        "research_directions": directions,
        "pwc_task": pwc_data.get("task_name", ""),
        "pwc_url": pwc_data.get("task_url", ""),
        "sota_results": pwc_data.get("sota_results", []),
        "interdisciplinary": interdisciplinary,
    }

    print(f"[Agent 3] Done")
    return result


def build_interdisciplinary(keywords: List[str], title: str) -> str:
    """Suggest an interdisciplinary research connection."""
    title_lower = title.lower()
    kw_text = " ".join(keywords).lower()
    combined = title_lower + " " + kw_text

    suggestions = {
        "vision": "Combining computer vision with neuroscience-inspired architectures could yield more robust and interpretable visual representations, moving beyond purely data-driven approaches.",
        "language": "Integrating cognitive linguistics and psycholinguistics into NLP model design could improve alignment with human language understanding and reasoning patterns.",
        "reinforcement": "Bridging reinforcement learning with cognitive science and animal behavior research could unlock more sample-efficient exploration strategies inspired by biological agents.",
        "graph": "Combining graph neural networks with topological data analysis (TDA) could provide stronger theoretical foundations for learning on irregular structures.",
        "generation": "Connecting generative models with information-theoretic principles from thermodynamics could lead to more principled training objectives and better understanding of mode collapse.",
        "federated": "Bridging federated learning with game theory and mechanism design could yield provably incentive-compatible protocols for real-world deployment.",
        "medical": "Integrating causal inference frameworks into medical AI could shift models from correlation-based predictions to clinically actionable causal reasoning.",
    }

    for key, suggestion in suggestions.items():
        if key in combined:
            return suggestion

    return "Connecting this work with adjacent fields — such as cognitive science, information theory, or formal verification — could open new research directions beyond current empirical benchmarks."