# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Topic Filter Agent: async pipeline that collects trending topics from 10+ sources (HN, Reddit, GitHub, Dev.to, Product Hunt, competitor blogs, NewsAPI, Google Trends), filters via regex keyword matching, scores by ROI potential, optionally clusters with LLM, and exports for downstream DR Agent content generation.

Tech stack: Flask 3.x, SQLAlchemy 2.x (SQLite dev / PostgreSQL prod), httpx async, OpenAI API (via DeepWisdom proxy), Vanilla JS SPA frontend.

## Commands

```bash
# Start dev server (port 5001)
/home/jason/miniconda3/envs/topic-filter/bin/python run.py

# Production
gunicorn -w 4 -b 0.0.0.0:5001 "app:create_app()"

# Lint
ruff check app/
black app/

# Trigger collection
curl -X POST http://localhost:5001/api/topic-agent/collect
curl -X POST http://localhost:5001/api/topic-agent/collect -H "Content-Type: application/json" -d '{"sources": ["hn", "blog"]}'

# Search-based collection (bypasses relevance filtering)
curl -X POST http://localhost:5001/api/topic-agent/search-collect

# Export
curl "http://localhost:5001/api/topic-agent/export?type=VIBE_BUSINESS&format=csv" -o vibe.csv

# LLM clustering with DR prompts (hot topics)
curl -X POST http://localhost:5001/api/topic-agent/cluster \
  -H "Content-Type: application/json" \
  -d '{
    "type": "VIBE_BUSINESS",
    "min_engagement": 50,
    "exclude_keywords": ["AITA", "AITAH", "AIO", "Chancellor", "Trump", "Biden", "Christmas", "fiance", "wedding", "girlfriend", "boyfriend", "husband", "wife"],
    "sort_by": "engagement",
    "max_topics": 20,
    "days": 30,
    "limit": 100
  }'

# Migration scripts
/home/jason/miniconda3/envs/topic-filter/bin/python scripts/update_vibe_types.py
/home/jason/miniconda3/envs/topic-filter/bin/python scripts/reclassify_vibe_types.py
```

## Architecture

### Pipeline Flow

```
Crawlers (10 sources) --> RawTopic
    |
TopicCollector.collect_all() [async concurrent]
    |
TopicMatcher.quick_match() [regex + entity extraction]
    | MatchResult
TopicScorer.calculate_total_score()
    | scores dict
FilteredTopic [SQLAlchemy] --> SQLite DB
    |
    +--> TopicSuggester (optional) --> AI-generated title/keywords/angle
    +--> TopicClusterer (optional) --> LLM-aggregated topic clusters + DR prompts
    |
API --> Web UI / JSON / CSV / Excel export
```

### Core Components

| File | Role |
|------|------|
| `app/core/collector.py` | Pipeline orchestrator. Defines three bypass source sets (COMPETITOR_BLOGS, SEARCH_SOURCES, VIBE_BUSINESS_SOURCES) that skip keyword matching |
| `app/core/matcher.py` | Two-stage matching: static keywords (5 categories with weights 0.8-1.0) + dynamic entity extraction (14 regex patterns for AI models/tools/frameworks) |
| `app/core/scorer.py` | Score formula: `relevance*0.4 + trend*0.2 + freshness*0.4` (0-100 scale) |
| `app/core/keywords.py` | MGX keyword taxonomy and per-source engagement benchmarks |
| `app/core/clusterer.py` | LLM topic clustering with batch processing (splits into 10-topic batches for max_topics > 10). Generates DR prompts with Atoms.dev product integration and internal links |
| `app/core/article_writer.py` | X/Twitter content generation with iteration support |
| `app/core/llm.py` | Async OpenAI client with retry, proxy, and multi-strategy JSON parsing |
| `app/core/suggester.py` | LLM-powered SEO suggestions per topic |
| `app/core/scheduler.py` | APScheduler periodic collection (disabled by default) |
| `app/models/topic.py` | FilteredTopic SQLAlchemy model, TopicType/TopicStatus enums |
| `app/api/topics.py` | All REST endpoints under `/api/topic-agent/` |
| `app/static/index.html` | SPA frontend (vanilla JS) |

### Crawlers

All in `app/core/crawlers/`, extending `BaseCrawler` with async `collect(limit) -> list[RawTopic]`. Use `httpx.AsyncClient` with proxy.

Registry in `__init__.py` (`CRAWLER_REGISTRY` dict with class, name, frequency, priority).

| Tier | Registry Keys | Notes |
|------|---------------|-------|
| 1 | `hn`, `reddit`, `github` | High-signal daily |
| 2 | `devto`, `blog`, `manus`, `cursor`, `lovable`, `producthunt` | `manus`/`cursor`/`lovable` extend `HtmlBlogCrawler` in `html_blog.py` |
| 3 | `news`, `trends` | `news` requires `NEWS_API_KEY` |

To add a crawler: create file in `crawlers/`, extend `BaseCrawler`, implement `collect()` + `source_name`, register in `CRAWLER_REGISTRY`.

### Key Design Decisions

**Bypass filtering**: Three source sets in `collector.py` skip keyword matching and score thresholds. Bypass sources get `relevance_score=0.8` automatically. VIBE_BUSINESS_SOURCES (22 subreddits + Product Hunt + Show HN) are auto-classified as VIBE_BUSINESS topic type.

**Batch clustering**: When `max_topics > 10`, the clusterer splits sources into chunks and makes multiple LLM calls of 10 topics each, then aggregates. This works around the LLM's tendency to produce fewer high-quality clusters in a single call. Each batch maps source indices back to the global source list via `source_offset`.

**LLM JSON parsing**: `LLMClient.chat_json()` tries 4 parse strategies (direct, markdown block extraction, JSON object search, array wrapping). Returns `{"raw_response": ..., "parse_error": True}` on failure instead of raising.

**Source filtering shortcut**: `source=blog` in API queries matches all blog sources via `LIKE 'blog:%'`. Use `source=blog:cursor` for specific blogs.

**DR prompt product integration**: `_generate_dr_prompt()` in clusterer.py includes Atoms.dev product information (7 AI agents, key features, stats) and internal links (`/usecases`, `/pricing`, `/blog`, `/video`, `/explorer`) for SEO content generation.

### API Routes

Base: `/api/topic-agent/`

| Route | Method | Key params |
|-------|--------|------------|
| `/topics` | GET | status, source, type, min_score, days, search, sort_by, page, per_page |
| `/topics/<id>` | GET | |
| `/topics/review` | POST | {topic_ids, action, reviewer} |
| `/topics/<id>/suggest` | POST | |
| `/topics/batch-suggest` | POST | {limit, status, force} |
| `/collect` | POST | {sources?} |
| `/search-collect` | POST | {queries?} |
| `/export` | GET | format=json\|csv\|markdown\|excel, status, type, limit, days |
| `/stats` | GET | days |
| `/cluster` | POST | {days, min_score, type, source, limit, exclude_keywords, sort_by, format, max_topics} |
| `/articles` | POST | {topic_id, temperature?} |
| `/articles/<id>` | GET | |
| `/articles/<id>/feedbacks` | POST | {feedback} |
| `/scheduler/*` | GET/POST | status, pause, resume, trigger |

### Database

SQLite (`topic_filter.db`). Single model: `FilteredTopic`. Status workflow: `pending` -> `approved` | `rejected`. Dedup via `source_id` unique constraint.

## Environment Variables

See `.env.example`. Key variables:

```bash
OPENAI_API_KEY=...                          # Required
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1  # DeepWisdom proxy endpoint
OPENAI_MODEL=gpt-4o
HTTP_PROXY=http://172.29.48.1:7897          # Required for China network
HTTPS_PROXY=http://172.29.48.1:7897
PORT=5001
TOPIC_MIN_SCORE=50                          # Score threshold (0-100)
TOPIC_FRESHNESS_HOURS=72                    # Freshness decay window
NEWS_API_KEY=...                            # Optional, enables news crawler
```

Scheduler is disabled by default (`COLLECTION_ENABLE_SCHEDULE=false`). LLM matching is disabled by default (`USE_LLM_MATCHING=false`), regex-only.

## Related Projects

| Project | Path | Purpose |
|---------|------|---------|
| ExternalMetricsMonitor | `/mnt/d/SEO_develop/ExternalMetricsMonitor` | GA4/GSC 监控，包含 50 个 insights 页面流量追踪 |

`ExternalMetricsMonitor/app/config/insights_whitelist.json` 包含 50 个 atoms.dev/insights 页面的 UUID 和标题映射。

## Documentation

| File | Purpose |
|------|---------|
| `docs/insights-interlink-strategy.md` | Atoms.dev Insights 内链策略方案（供团队讨论） |
| `docs/DR_BENCHMARK.md` | DeepResearch 文章质量评估标准 |
| `plans/feat-insights-usecase-interlink-system.md` | Insights ↔ UseCases ↔ AppWorld 内链闭环实现计划 |
| `atoms_insights.md` | 50 篇 insights 文章列表及质量评级 |

## Current Focus: Insights 内链策略

目标：围绕 43 个 UseCases + AppWorld 数据，生成配套 Insights 文章，建立三者之间的内链转化闭环。

待团队决策：
1. Insights 产品信息策略（教程模式 vs 硬塞植入）
2. URL 结构（UUID vs slug）
3. AppWorld 数据获取方式
4. 已有 50 篇 Insights 处理方案
