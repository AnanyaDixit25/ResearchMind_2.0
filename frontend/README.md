# ResearchMind 🔬
An AI-powered 5-agent research assistant for exploring 719,818 ArXiv CS/ML papers.
Runs 100% locally on CPU. No paid APIs.

## Agents
| Agent | What it does |
|---|---|
| 🔍 Search & Discovery | Hybrid BM25 + semantic search |
| 🔬 Literature Agent | Full text fetch + BART summarization |
| 💡 Hypothesis Agent | Research gaps + KeyBERT + PapersWithCode |
| ⚗️ Pipeline Agent | Task classification + model recommendations |
| 💬 Q&A Agent | RoBERTa + Flan-T5 interactive paper QA |

## Tech Stack
Python · FastAPI · PostgreSQL · ChromaDB · React · Tailwind CSS
BART-large-CNN · MiniLM · RoBERTa-SQuAD2 · Flan-T5-base · KeyBERT

## Setup

### Backend
```bash
python -m venv venv
.\venv\Scripts\activate        # Windows
pip install -r requirements.txt
python scripts/setup_db.py
python -m backend.ingestion.load_kaggle
python -m backend.ingestion.build_index
uvicorn backend.main:app --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Dataset
Download [filtered_ai_ml_papers.csv](https://www.kaggle.com/datasets/Cornell-University/arxiv)
and place it in the `data/` folder before running ingestion.

## Models
All models download automatically on first run via HuggingFace.
No manual model download needed.