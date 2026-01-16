# Topic Filter Agent

Automated collection and intelligent filtering of trending topics relevant to MGX keywords.

## Quick Start

```bash
# Setup
cd TopicFilterAgent
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # Edit with your API keys

# Run
python run.py             # http://localhost:5000
```

## Features

- **Multi-Source Collection**: HN, Reddit, GitHub Trending, Dev.to, Competitor Blogs
- **Keyword Matching**: 4-tier MGX keyword system (Core, Brand, Trending, Long-tail)
- **Scoring Algorithm**: Relevance (40%) + Trend (30%) + Freshness (30%)
- **Web UI**: Review, approve/reject, batch actions, export
- **JSON Export**: Ready for DR Agent consumption

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/topic-agent/topics` | List topics with filters |
| GET | `/api/topic-agent/topics/{id}` | Get topic detail |
| POST | `/api/topic-agent/topics/review` | Batch approve/reject |
| POST | `/api/topic-agent/collect` | Trigger collection |
| GET | `/api/topic-agent/export` | Export approved topics |
| GET | `/api/topic-agent/stats` | Dashboard stats |

## Project Structure

```
TopicFilterAgent/
├── run.py                  # Entry point
├── app/
│   ├── __init__.py         # Flask factory
│   ├── config.py           # Configuration
│   ├── extensions.py       # Flask extensions
│   ├── models/
│   │   └── topic.py        # FilteredTopic model
│   ├── api/
│   │   └── topics.py       # API routes
│   ├── core/
│   │   ├── keywords.py     # MGX keyword config
│   │   ├── matcher.py      # Keyword + LLM matching
│   │   ├── scorer.py       # Scoring algorithm
│   │   ├── collector.py    # Orchestrator
│   │   └── crawlers/       # Source crawlers
│   └── static/
│       └── index.html      # SPA frontend
└── tests/
```

## Environment Variables

```bash
FLASK_ENV=development
SECRET_KEY=xxx
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1
HTTP_PROXY=http://172.21.224.1:7897
TOPIC_MIN_SCORE=50
```

## Tech Stack

- Backend: Flask 3.x, SQLAlchemy
- Database: SQLite (dev) / PostgreSQL (prod)
- LLM: OpenAI GPT-4o
- Frontend: Vanilla JS SPA
