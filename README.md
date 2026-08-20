# Broadsheet

Broadsheet is a personal, full-stack news aggregation and verification platform. It combines automated news ingestion, dense vector search, narrative clustering, and LLM-assisted claim extraction and fact-checking inside a digital broadsheet reading experience.

---

## Overview

This is an experimental self-project built to explore practical applications of LLMs, embedding models, and vector search on live news feeds. Rather than relying on black-box recommendation feeds, Broadsheet provides transparent personalization controls, claim-by-claim verification, narrative clustering across sources, and content quality heuristics.

### What it does:
- **News Ingestion & Storage**: Ingests articles from GDELT, RSS feeds, and NewsAPI. Cleans article content using Trafilatura, generates dense embeddings with SentenceTransformers, and stores records in PostgreSQL and vector representations in Qdrant.
- **Narrative & Topic Clustering**: Groups articles covering the same ongoing story or event using HDBSCAN clustering over article embeddings.
- **Automated Claim Extraction & Fact-Checking (Truth Engine)**: Deconstructs article text into individual verifiable factual statements, retrieves live search evidence using the Tavily Search API, and evaluates veracity and confidence using an LLM.
- **Personal News Constitution (PNC)**: Configurable profile settings (verification threshold, diversity weight, bias tolerance, topic focus, and reading depth) used to score and personalize article feeds.
- **AI Slop & Sensationalism Meter**: Heuristic and LLM-based quality analysis to detect low-information content, filler, and potential clickbait.
- **Perspective Rephrasing & Spoken Scripts**: Rephrases article summaries across different analytical lenses (empiricist, rationalist, narrative, pragmatist, humanist) and generates audio scripts played via the browser's Web Speech API.
- **Reader History & Leaderboard**: Tracks reading time, bookmarks, reactions, and streaks with a gamified engagement score computed in Redis.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy (asyncpg), Pydantic v2, Uvicorn |
| **Databases & Cache** | PostgreSQL (relational), Qdrant (vector search), Redis (caching & leaderboard) |
| **AI / NLP & Search** | Groq (Llama 3.1/3.3), OpenAI (GPT-4o/mini), Google Gemini, SentenceTransformers (`all-MiniLM-L6-v2`), spaCy, HDBSCAN, Tavily Search API, Trafilatura |
| **Frontend** | React 19, Vite, Framer Motion, Lucide Icons, CSS Modules |
| **Package Management** | `uv` (Python), `npm` (Node.js) |
| **Local Infrastructure** | Docker Compose |

---

## Project Structure

```
├── backend/
│   ├── api/                  # FastAPI route handlers
│   │   ├── auth.py           # JWT signup, login, and user profile
│   │   ├── checker.py        # Fact-checking & claim verification endpoints
│   │   ├── clusters.py       # Narrative and topic cluster endpoints
│   │   ├── engagement.py     # Comments, reactions, bookmarks, read history
│   │   ├── feed.py           # Paginated and personalized article feed
│   │   ├── leaderboard.py    # Epistemic engagement rankings
│   │   ├── pnc.py            # Personal News Constitution configuration
│   │   ├── rephrase.py       # Perspective-based article rephrasing
│   │   └── voice.py          # Broadcast / narration script generator
│   ├── core/                 # Shared database clients, LLM abstraction, auth
│   ├── schemas/              # Pydantic request and response models
│   ├── services/             # Core business logic & pipeline components
│   │   ├── clustering/       # HDBSCAN clustering engine
│   │   ├── fact_checker/     # Claim extraction & Tavily verification engine
│   │   ├── ingestion/        # Continuous GDELT/RSS ingestion pipeline
│   │   ├── leaderboard/      # Scoring and leaderboard engine
│   │   ├── pnc_service.py    # Constitution-based feed scoring
│   │   └── slop_detector/    # Content quality and clickbait detection
│   ├── config.py             # Central application settings via Pydantic
│   └── main.py               # FastAPI application entrypoint
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios client and API wrappers
│   │   ├── components/       # ArticlePanel, ClaimCard, ClusterViz, Navbar, SlopMeter, etc.
│   │   ├── pages/            # Feed, TruthEngine, Constitution, Leaderboard, Auth
│   │   └── styles/           # Broadsheet design tokens and CSS modules
│   └── package.json
├── scripts/                  # Utility scripts for category assignment, slop backfill, schema export
├── docker-compose.yml        # Local PostgreSQL, Redis, and Qdrant services
└── pyproject.toml            # Python dependencies and project metadata
```

---

## Getting Started

### 1. Prerequisites
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- [Node.js](https://nodejs.org/) v18+ & `npm`
- [Docker](https://www.docker.com/) & Docker Compose

### 2. Start Infrastructure Services
Start PostgreSQL, Redis, and Qdrant locally:
```bash
docker compose up -d
```

### 3. Backend Setup
1. Create and populate the environment file:
   ```bash
   cp backend/.env.example backend/.env
   ```
2. Configure your API keys in `backend/.env`:
   - `GROQ_API_KEY` (or `OPENAI_API_KEY` / `GEMINI_API_KEY`) for LLM inference.
   - `TAVILY_API_KEY` for fact-checking web search.
   - `JWT_SECRET` (generate any secure random string).
   - `POSTGRES_URL` (defaults to local docker instance).
3. Install dependencies and start the backend server:
   ```bash
   uv sync
   uv run uvicorn backend.main:app --reload --port 8000
   ```
The API will be available at `http://localhost:8000` (interactive docs at `http://localhost:8000/docs`).

### 4. Frontend Setup
From the repository root:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Utility Scripts & Ingestion

- **Run Continuous Ingestion**: Fetches recent articles from GDELT, extracts text, embeds vectors, and indexes into Postgres/Qdrant:
  ```bash
  uv run python backend/services/ingestion/continuous_pipeline.py --limit 50
  ```
- **Categorize Articles**: Assigns topical categories to unclassified articles using semantic similarity:
  ```bash
  uv run python scripts/assign_categories.py
  ```
- **Backfill Slop Scores**: Runs quality checks on existing articles in the database:
  ```bash
  uv run python scripts/backfill_ai_slop.py
  ```

---

## Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `POSTGRES_URL` | Async PostgreSQL connection string | `postgresql+asyncpg://postgres:postgrespassword@localhost:5432/news_db` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `QDRANT_URL` | Qdrant vector database URL | `http://localhost:6333` |
| `JWT_SECRET` | Secret key for signing auth tokens | Any strong random string |
| `LLM_PROVIDER` | LLM backend to use (`groq`, `openai`, `gemini`) | `groq` |
| `GROQ_API_KEY` | API key for Groq Cloud | Optional if using another provider |
| `OPENAI_API_KEY` | API key for OpenAI | Optional |
| `GEMINI_API_KEY` | API key for Google Gemini | Optional |
| `TAVILY_API_KEY` | API key for Tavily Web Search (fact-checking) | Required for Truth Engine |
| `NEWS_API_KEY` | NewsAPI key for optional supplemental feeds | Optional |

---

## Notes & Limitations

- **Fact-Checking Scope**: Automated claim verification relies on Tavily search queries and LLM synthesis. Results are algorithmic assessments based on currently indexed search results and should be reviewed with appropriate context.
- **Model Keys**: Features requiring LLM generation (claim extraction, rephrasing, voice scripts, slop classification) require valid API keys for the configured provider.
- **Self-Project Status**: This is a standalone personal portfolio/experimental project developed for research and learning purposes.
