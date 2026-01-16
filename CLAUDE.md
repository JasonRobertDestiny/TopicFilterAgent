# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Topic Filter Agent collects trending topics from 10 external sources (HN, Reddit, GitHub, Dev.to, blogs, NewsAPI, Google Trends), filters against MGX keywords using regex + optional LLM, scores by ROI potential, and exports for downstream DR Agent content generation.

## Commands

```bash
# Development server
./start.sh
# or directly:
/home/jason/miniconda3/envs/topic-filter/bin/python run.py

# Production
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"

# Database migrations
flask db migrate -m "message"
flask db upgrade

# Lint
ruff check app/
black app/

# Trigger collection via API
curl -X POST http://localhost:5000/api/topic-agent/collect
curl -X POST http://localhost:5000/api/topic-agent/collect -H "Content-Type: application/json" -d '{"sources": ["hn", "blog"]}'
```

## Architecture

### Pipeline Flow

```
Crawlers (10 sources) → RawTopic
    ↓
TopicCollector.collect_all() [async concurrent]
    ↓
TopicMatcher.quick_match() [regex + entity extraction]
    ↓ MatchResult
TopicScorer.calculate_total_score()
    ↓ scores dict
FilteredTopic [SQLAlchemy] → DB
    ↓
API → Web UI / JSON export
```

### Core Components

| File | Purpose |
|------|---------|
| `app/core/collector.py` | Pipeline orchestrator: collect → match → score → store |
| `app/core/matcher.py` | Regex keyword matching + dynamic entity extraction |
| `app/core/scorer.py` | Scoring: `relevance*0.4 + trend*0.2 + freshness*0.4` (0-100) |
| `app/core/keywords.py` | MGX keyword taxonomy (core/brand/trending/longtail/topics) |
| `app/core/crawlers/` | Async crawlers inheriting `BaseCrawler` |

### Crawlers

All use `httpx.AsyncClient` with proxy support (`HTTP_PROXY`/`HTTPS_PROXY` env vars).

| Tier | Sources | Priority |
|------|---------|----------|
| 1 | `hn`, `reddit`, `github` | High-signal daily |
| 2 | `devto`, `blog`, `manus`, `cursor`, `lovable` | Content sources |
| 3 | `news` (requires `NEWS_API_KEY`), `trends` | News/trends |

**Adding crawlers:**
1. Create `app/core/crawlers/{name}.py` extending `BaseCrawler`
2. Implement `collect(limit) -> list[RawTopic]` and `source_name` property
3. Register in `app/core/crawlers/__init__.py` `CRAWLER_REGISTRY`

### Competitor Intelligence

`collector.py` defines `COMPETITOR_BLOGS` set. Topics from these sources bypass keyword matching and score thresholds for competitive intelligence:
```python
COMPETITOR_BLOGS = {"blog:cursor", "blog:replit", "blog:lovable", "blog:vercel", "blog:supabase", "blog:manus"}
```

### Keyword Matching

`matcher.py` uses two-stage matching:
1. **Static keywords**: 5 categories in `MGX_KEYWORDS` (core, brand, trending, longtail, topics) with weights 0.8-1.0
2. **Dynamic entity extraction**: 14 regex patterns catch AI models/tools not in static list

Entity patterns cover: model versions (gpt-4.5, claude-3.5-sonnet, deepseek-v3, qwen, mistral), products (cursor, devin, manus, bolt.new), frameworks (langchain, autogen, crewai), technical terms (rag, mcp, lora, fine-tuning).

**Relevance scoring**: `base_score = 0.5 + len(matched_keywords) * 0.08`, capped at 1.0, multiplied by category weight.

**Topic type classification**: Regex patterns classify into `HOW_TO`, `COMPARISON`, `PRODUCT_LAUNCH`, `AI_MODEL_RELEASE`, `SERVICE_OUTAGE`, `TECH_BENCHMARK`, `OPEN_SOURCE`, `MULTI_AGENT`.

### API Routes

Base: `/api/topic-agent/`

| Route | Method | Purpose |
|-------|--------|---------|
| `/topics` | GET | List with filters (status, source, type, min_score, days, search, sort_by, page, per_page) |
| `/topics/<id>` | GET | Topic detail |
| `/topics/review` | POST | Batch approve/reject `{topic_ids, action, reviewer, rejection_reason?}` |
| `/collect` | POST | Trigger collection `{sources?}` |
| `/export` | GET | Export (`format=csv|json`, `status`, `limit`, `include_suggestions`) |
| `/stats` | GET | Dashboard stats (`days` param) |

**Source filtering**: `source=blog` matches all blog sources via `LIKE 'blog:%'`. Use `source=blog:cursor` for specific blog.

### Database

SQLite (`topic_filter.db`). Model: `FilteredTopic` in `app/models/topic.py`.

Status: `pending` → `approved` | `rejected`

Deduplication via `source_id` unique constraint.

## Environment Variables

```bash
# Required
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1
OPENAI_MODEL=gpt-4o
HTTP_PROXY=http://172.21.224.1:7897
HTTPS_PROXY=http://172.21.224.1:7897

# Optional
TOPIC_MIN_SCORE=50          # Default score threshold
TOPIC_FRESHNESS_HOURS=72    # Freshness decay window
NEWS_API_KEY=...            # For news crawler
DATABASE_URL=...            # PostgreSQL for production
```

## Key Data Structures

```python
@dataclass
class RawTopic:
    source_id: str      # dedup key (e.g., "hn_12345", "blog:cursor_abc")
    topic_text: str
    source: str         # hn/reddit/github/devto/blog:cursor/etc.
    source_url: str
    engagement: int
    comments: int
    published_at: Optional[datetime]

@dataclass
class MatchResult:
    is_relevant: bool
    relevance_score: float      # 0-1
    matched_category: str       # core/brand/trending/longtail/competitor_intelligence
    matched_keywords: list[str]
    topic_type: str             # AI_MODEL_RELEASE, PRODUCT_LAUNCH, HOW_TO, COMPARISON, etc.
    reasoning: str
```

## Scoring Details

- **Relevance** (40%): From matcher, keyword hits weighted by category
- **Trend** (20%): `engagement / source_p90_benchmark`, capped at 1.0
- **Freshness** (40%): Linear decay over 72 hours

Benchmarks defined in `keywords.py` `ENGAGEMENT_BENCHMARKS` per source.
